"""Lossless record aggregation for FM27 Editor XML exports.

The Editor serializes each advanced rule and database change as a direct
<record> child of a top-level list. Keep those records as raw XML bytes: a full
ElementTree rewrite can change fields that the Editor expects verbatim.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


class AggregationError(ValueError):
    """The manifest or an XML source cannot be merged safely."""


class ExistingOutputError(AggregationError):
    """An output already exists and needs an explicit overwrite choice."""


GROUP_IDS = ("rule_group", "continent_rule_group", "international_rule_group")
DIRECT_RECORD = re.compile(rb"(?ms)^\t\t<record>.*?^\t\t</record>")


@dataclass(frozen=True)
class Section:
    body_start: int
    body_end: int
    records: tuple[bytes, ...]
    self_closing: bool = False


@dataclass(frozen=True)
class Source:
    name: str
    path: Path
    data: bytes
    root: ET.Element
    rules: tuple[bytes, ...]
    changes: tuple[bytes, ...]
    selected_rules: tuple[bytes, ...]
    selected_changes: tuple[bytes, ...]


def _section(data: bytes, root: ET.Element, list_id: str, *, optional: bool = False) -> Section | None:
    token = re.escape(list_id.encode("ascii"))
    start_matches = list(
        re.finditer(rb"(?m)^\t<list id=\"" + token + rb"\">[ \t]*\r?\n", data)
    )
    element = root.find(f'./list[@id="{list_id}"]')
    if not start_matches:
        if optional and element is None:
            return None
        if optional and element is not None and len(element) == 0:
            empty_matches = list(re.finditer(
                rb'(?m)^\t<list id="' + token + rb'"[ \t]*/>[ \t]*(?:\r?\n|$)', data
            ))
            if len(empty_matches) == 1:
                match = empty_matches[0]
                return Section(match.start(), match.end(), (), self_closing=True)
        raise AggregationError(f"Missing top-level <list id={list_id!r}> in FM Editor XML")
    if len(start_matches) != 1 or element is None:
        raise AggregationError(f"Ambiguous top-level {list_id} list")
    body_start = start_matches[0].end()
    close = re.search(rb"(?m)^\t</list>[ \t]*(?:\r?\n|$)", data[body_start:])
    if close is None:
        raise AggregationError(f"Unclosed top-level {list_id} list")
    body_end = body_start + close.start()
    body = data[body_start:body_end]
    matches = list(DIRECT_RECORD.finditer(body))
    cursor = 0
    for match in matches:
        if body[cursor:match.start()].strip():
            raise AggregationError(f"Unsupported direct child in {list_id} list")
        cursor = match.end()
    if body[cursor:].strip() or len(matches) != len(element):
        raise AggregationError(f"Could not preserve every record in {list_id} list")
    if any(child.tag != "record" for child in element):
        raise AggregationError(f"Non-record direct child in {list_id} list")
    return Section(body_start, body_end, tuple(match.group() for match in matches))


def _indices(selector: Any, count: int, source_name: str) -> list[int]:
    if selector == "all":
        return list(range(count))
    if isinstance(selector, dict) and set(selector) == {"start", "stop"}:
        start, stop = selector["start"], selector["stop"]
        if type(start) is not int or type(stop) is not int:
            raise AggregationError(f"{source_name}: rule range must use integer bounds")
        selected = list(range(start, stop))
    elif isinstance(selector, list):
        selected = selector
    else:
        raise AggregationError(f"{source_name}: rules must be 'all', a range or index list")
    if not selected or any(type(i) is not int or i < 0 or i >= count for i in selected):
        raise AggregationError(f"{source_name}: rule selection is empty or out of range")
    if len(selected) != len(set(selected)):
        raise AggregationError(f"{source_name}: duplicate rule index")
    return selected


def _load_source(config: dict[str, Any], manifest_dir: Path) -> Source:
    name = config.get("name")
    raw_path = config.get("path")
    if not isinstance(name, str) or not name.strip() or not isinstance(raw_path, str):
        raise AggregationError("Each source needs a nonempty name and path")
    path = (manifest_dir / raw_path).resolve()
    if not path.is_file():
        raise AggregationError(f"{name}: XML file not found: {path}")
    data = path.read_bytes()
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise AggregationError(f"{name}: invalid XML: {error}") from error
    if root.tag != "record":
        raise AggregationError(f"{name}: expected an FM Editor <record> root")
    rules_section = _section(data, root, "files")
    changes_section = _section(data, root, "db_changes", optional=True)
    assert rules_section is not None
    rules = rules_section.records
    changes = changes_section.records if changes_section else ()
    chosen = _indices(config.get("rules", "all"), len(rules), name)
    include_changes = config.get("db_changes", True)
    if type(include_changes) is not bool:
        raise AggregationError(f"{name}: db_changes must be true or false")
    return Source(
        name, path, data, root, rules, changes,
        tuple(rules[i] for i in chosen), changes if include_changes else (),
    )


def _value(record: ET.Element, field: str) -> str | None:
    element = record.find(f'./*[@id="{field}"]')
    return element.get("value") if element is not None else None


def _competition_keys(element: ET.Element) -> set[str]:
    targets: set[str] = set()
    direct = element.find('./*[@id="competition"]')
    entries = [direct] if direct is not None else []
    bundled = element.find('./list[@id="competitions"]')
    if bundled is not None:
        entries.extend(bundled)
    for entry in entries:
        if entry is None:
            continue
        if entry.tag != "record":
            if entry.get("value"):
                targets.add(f"competition:{entry.get('value')}")
            continue
        dbid = entry.find('./*[@id="DBID"]')
        if dbid is not None and dbid.get("value"):
            targets.add(f"competition-db:{dbid.get('value')}")
        inner = entry.find('./*[@id="competition"]')
        if inner is not None:
            if inner.tag == "record":
                inner = inner.find('./*[@id="competition"]')
            if inner is not None and inner.get("value"):
                targets.add(f"competition:{inner.get('value')}")
    return targets


def _rule_keys(raw: bytes) -> set[str]:
    element = ET.fromstring(raw)
    targets = _competition_keys(element)
    if _value(element, "file_type") == "nation":
        nation = element.find('./*[@id="nation"]')
        if nation is not None:
            nation_id = _value(nation, "Nnat") if nation.tag == "record" else nation.get("value")
            if nation_id:
                targets.add(f"nation:{nation_id}")
    if not targets:
        # Unknown rule types can still collide if copied unchanged.
        targets.add(f"exact:{hashlib.sha256(ET.tostring(element)).hexdigest()}")
    return targets


def _change_key(raw: bytes) -> str:
    element = ET.fromstring(raw)
    fields = tuple(_value(element, field) for field in
                   ("database_table_type", "db_unique_id", "property"))
    if all(fields):
        return "database:" + ":".join(fields)
    return f"exact:{hashlib.sha256(ET.tostring(element)).hexdigest()}"


def _check_collisions(sources: list[Source]) -> None:
    rule_owners: dict[str, str] = {}
    change_owners: dict[str, str] = {}
    for source in sources:
        for raw in source.selected_rules:
            for key in _rule_keys(raw):
                owner = rule_owners.get(key)
                if owner is not None and owner != source.name:
                    raise AggregationError(
                        f"Rule collision on {key}: {owner} and {source.name}. "
                        "Select one version of this rule."
                    )
                rule_owners[key] = source.name
        for raw in source.selected_changes:
            key = _change_key(raw)
            owner = change_owners.get(key)
            if owner is not None and owner != source.name:
                raise AggregationError(
                    f"Database change collision on {key}: {owner} and {source.name}. "
                    "Select one source for this field."
                )
            change_owners[key] = source.name


def _render_records(records: list[bytes], newline: bytes) -> bytes:
    if not records:
        return b""
    return newline.join(records) + newline


def _remove_verification_marker(data: bytes) -> bytes:
    marker = re.search(rb"(?m)^\t<list id=\"verf\">[ \t]*\r?\n", data)
    if marker is None:
        return data
    close = re.search(rb"(?m)^\t</list>[ \t]*(?:\r?\n|$)", data[marker.end():])
    if close is None:
        raise AggregationError("Unclosed verification marker")
    end = marker.end() + close.end()
    return data[:marker.start()] + data[end:]


def _replace_section(data: bytes, list_id: str, records: list[bytes], newline: bytes) -> bytes:
    root = ET.fromstring(data)
    section = _section(data, root, list_id, optional=list_id == "db_changes")
    rendered = _render_records(records, newline)
    if section is None:
        if list_id != "db_changes":
            raise AggregationError(f"Missing {list_id} list")
        end = data.rfind(b"</record>")
        if end < 0:
            raise AggregationError("Missing root closing tag")
        new_list = b'\t<list id="db_changes">' + newline + rendered + b'\t</list>' + newline
        return data[:end] + new_list + data[end:]
    if section.self_closing:
        new_list = b'\t<list id="db_changes">' + newline + rendered + b'\t</list>' + newline
        return data[:section.body_start] + new_list + data[section.body_end:]
    return data[:section.body_start] + rendered + data[section.body_end:]


def _active_group(root: ET.Element) -> str:
    active = [group for group in GROUP_IDS if root.find(f'./record[@id="{group}"]') is not None]
    if len(active) != 1:
        raise AggregationError(
            f"Primary XML must have exactly one active rule group; found {active}"
        )
    return active[0]


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def build(manifest_path: Path, *, overwrite: bool = False) -> dict[str, Any]:
    manifest_path = manifest_path.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("format") != 1:
        raise AggregationError("Manifest must be an object with format: 1")
    raw_sources = manifest.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise AggregationError("Manifest needs a nonempty sources list")
    if any(not isinstance(item, dict) for item in raw_sources):
        raise AggregationError("Every source must be an object")
    sources = [_load_source(item, manifest_path.parent) for item in raw_sources]
    names = [source.name for source in sources]
    if len(names) != len(set(names)):
        raise AggregationError("Source names must be unique")
    primary_name = manifest.get("primary")
    if primary_name not in names:
        raise AggregationError("primary must name one of the sources")
    primary = next(source for source in sources if source.name == primary_name)
    group = _active_group(primary.root)
    ordered = [primary] + [source for source in sources if source is not primary]
    if not primary.selected_rules:
        raise AggregationError("The primary source has no selected rules")
    _check_collisions(ordered)

    raw_output = manifest.get("output")
    if not isinstance(raw_output, str) or not raw_output.lower().endswith(".xml"):
        raise AggregationError("output must be an XML path")
    output = (manifest_path.parent / raw_output).resolve()
    report_path = output.with_suffix(".report.json")
    if any(output == source.path or report_path == source.path for source in sources):
        raise AggregationError("Output cannot overwrite an input XML")
    if not overwrite and (output.exists() or report_path.exists()):
        raise ExistingOutputError("Output already exists; use --overwrite to replace this trial")

    newline = b"\r\n" if b"\r\n" in primary.data else b"\n"
    rules = [raw for source in ordered for raw in source.selected_rules]
    changes = [raw for source in ordered for raw in source.selected_changes]
    result = _remove_verification_marker(primary.data)
    result = _replace_section(result, "files", rules, newline)
    result = _replace_section(result, "db_changes", changes, newline)
    try:
        parsed = ET.fromstring(result)
    except ET.ParseError as error:
        raise AggregationError(f"Generated XML did not parse: {error}") from error
    parsed_rules = parsed.find('./list[@id="files"]')
    parsed_changes = parsed.find('./list[@id="db_changes"]')
    if parsed_rules is None or parsed_changes is None:
        raise AggregationError("Generated XML lost a required list")
    if len(parsed_rules) != len(rules) or len(parsed_changes) != len(changes):
        raise AggregationError("Generated XML record count mismatch")
    if parsed.find('./list[@id="verf"]') is not None:
        raise AggregationError("Generated XML retained a stale verification marker")
    if _active_group(parsed) != group:
        raise AggregationError("Generated XML changed the primary rule group")

    report: dict[str, Any] = {
        "output": str(output),
        "sha256": hashlib.sha256(result).hexdigest(),
        "primary": primary.name,
        "primary_group": group,
        "advanced_rules": len(rules),
        "database_changes": len(changes),
        "editor_verification_scope": "Primary rule group only; verify each source separately before aggregation",
        "sources": [
            {
                "name": source.name,
                "path": str(source.path),
                "sha256": hashlib.sha256(source.data).hexdigest(),
                "selected_rules": len(source.selected_rules),
                "selected_database_changes": len(source.selected_changes),
            }
            for source in ordered
        ],
    }
    _write_atomic(output, result)
    _write_atomic(report_path, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return report
