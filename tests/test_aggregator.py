from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from fm27_xml_aggregator import AggregationError, build


def sample_xml(nation: int, competition: int, change: str, *, verified: bool = True) -> bytes:
    marker = (
        '\t<list id="verf">\r\n\t\t<string value="27.0.0"/>\r\n\t</list>\r\n'
        if verified else ""
    )
    content = (
        '<record>\r\n'
        f'\t<record id="rule_group"><integer id="nation" value="{nation}"/></record>\r\n'
        f'{marker}'
        '\t<list id="files">\r\n'
        '\t\t<record>\r\n'
        '\t\t\t<string id="file_type" value="comp"/>\r\n'
        f'\t\t\t<integer id="competition" value="{competition}"/>\r\n'
        '\t\t</record>\r\n'
        '\t</list>\r\n'
        '\t<list id="db_changes">\r\n'
        '\t\t<record>\r\n'
        '\t\t\t<integer id="database_table_type" value="25"/>\r\n'
        f'\t\t\t<large id="db_unique_id" value="{change}"/>\r\n'
        '\t\t\t<unsigned id="property" value="123"/>\r\n'
        '\t\t</record>\r\n'
        '\t</list>\r\n'
        '</record>\r\n'
    )
    return content.encode("utf-8")


def empty_changes(xml: bytes) -> bytes:
    start = xml.index(b'\t<list id="db_changes">')
    end = xml.index(b'\t</list>\r\n', start) + len(b'\t</list>\r\n')
    return xml[:start] + b'\t<list id="db_changes"/>\r\n' + xml[end:]


class AggregatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        (self.directory / "italy.xml").write_bytes(sample_xml(776, 32, "100"))
        (self.directory / "spain.xml").write_bytes(sample_xml(796, 67, "200"))

    def write_manifest(self, *, primary: str = "italy", spain_rules="all", spain_changes=True) -> Path:
        manifest = self.directory / "manifest.json"
        manifest.write_text(json.dumps({
            "format": 1,
            "primary": primary,
            "output": "merged.xml",
            "sources": [
                {"name": "spain", "path": "spain.xml", "rules": spain_rules,
                 "db_changes": spain_changes},
                {"name": "italy", "path": "italy.xml", "rules": "all",
                 "db_changes": True},
            ],
        }), encoding="utf-8")
        return manifest

    def test_primary_first_and_stale_verification_removed(self) -> None:
        report = build(self.write_manifest())
        root = ET.fromstring((self.directory / "merged.xml").read_bytes())
        self.assertEqual(root.find('./record[@id="rule_group"]/integer[@id="nation"]').get("value"), "776")
        self.assertEqual([r.find('./integer[@id="competition"]').get("value")
                          for r in root.find('./list[@id="files"]')], ["32", "67"])
        self.assertEqual(len(root.find('./list[@id="db_changes"]')), 2)
        self.assertIsNone(root.find('./list[@id="verf"]'))
        self.assertEqual(report["advanced_rules"], 2)
        self.assertEqual(report["database_changes"], 2)
        self.assertTrue((self.directory / "merged.report.json").exists())

    def test_can_select_rules_without_duplicate_database_changes(self) -> None:
        report = build(self.write_manifest(spain_rules={"start": 0, "stop": 1}, spain_changes=False))
        self.assertEqual(report["advanced_rules"], 2)
        self.assertEqual(report["database_changes"], 1)

    def test_self_closing_empty_database_changes_in_secondary_export(self) -> None:
        (self.directory / "spain.xml").write_bytes(empty_changes(sample_xml(796, 67, "200")))
        report = build(self.write_manifest())
        root = ET.fromstring((self.directory / "merged.xml").read_bytes())
        self.assertEqual(report["advanced_rules"], 2)
        self.assertEqual(report["database_changes"], 1)
        self.assertEqual(len(root.find('./list[@id="db_changes"]')), 1)

    def test_self_closing_empty_database_changes_in_primary_export(self) -> None:
        (self.directory / "italy.xml").write_bytes(empty_changes(sample_xml(776, 32, "100")))
        report = build(self.write_manifest())
        root = ET.fromstring((self.directory / "merged.xml").read_bytes())
        self.assertEqual(report["database_changes"], 1)
        self.assertEqual(len(root.find('./list[@id="db_changes"]')), 1)

    def test_colliding_rule_is_rejected(self) -> None:
        (self.directory / "spain.xml").write_bytes(sample_xml(796, 32, "200"))
        with self.assertRaisesRegex(AggregationError, "Rule collision"):
            build(self.write_manifest())
        self.assertFalse((self.directory / "merged.xml").exists())

    def test_colliding_database_field_is_rejected(self) -> None:
        (self.directory / "spain.xml").write_bytes(sample_xml(796, 67, "100"))
        with self.assertRaisesRegex(AggregationError, "Database change collision"):
            build(self.write_manifest())

    def test_existing_output_requires_overwrite(self) -> None:
        manifest = self.write_manifest()
        build(manifest)
        with self.assertRaisesRegex(AggregationError, "already exists"):
            build(manifest)
        build(manifest, overwrite=True)

    def test_international_primary_and_three_sources(self) -> None:
        world = sample_xml(0, 900, "300", verified=False).replace(
            b'<record id="rule_group"><integer id="nation" value="0"/></record>',
            b'<null id="rule_group"/>\r\n'
            b'\t<record id="international_rule_group"><integer id="id" value="900"/></record>',
        )
        (self.directory / "world.xml").write_bytes(world)
        manifest = self.directory / "world.json"
        manifest.write_text(json.dumps({
            "format": 1,
            "primary": "world",
            "output": "world-merged.xml",
            "sources": [
                {"name": "italy", "path": "italy.xml"},
                {"name": "spain", "path": "spain.xml"},
                {"name": "world", "path": "world.xml"},
            ],
        }), encoding="utf-8")
        report = build(manifest)
        root = ET.fromstring((self.directory / "world-merged.xml").read_bytes())
        self.assertEqual(report["primary_group"], "international_rule_group")
        self.assertEqual([r.find('./integer[@id="competition"]').get("value")
                          for r in root.find('./list[@id="files"]')], ["900", "32", "67"])
        self.assertEqual(len(root.find('./list[@id="db_changes"]')), 3)


if __name__ == "__main__":
    unittest.main()
