"""Create a portable ZIP of the Python source and Windows launchers."""

from __future__ import annotations

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent.parent
FILES = [
    ROOT / "README.md",
    ROOT / "README.en.md",
    ROOT / "RELEASE_NOTES.md",
    ROOT / "Avvia aggregatore.bat",
    ROOT / "Launch aggregator.bat",
    *sorted((ROOT / "fm27_xml_aggregator").glob("*.py")),
    *sorted((ROOT / "examples").glob("*.json")),
]


def main() -> int:
    version = sys.argv[1] if len(sys.argv) > 1 else "v0.1.0"
    if not version.startswith("v") or any(c not in "0123456789.v" for c in version):
        raise ValueError("Version must look like v0.1.0")
    archive = ROOT / "dist" / f"FM27-XML-Aggregator-{version}.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "w", ZIP_DEFLATED) as zip_file:
        for path in FILES:
            if not path.is_file():
                raise FileNotFoundError(path)
            zip_file.write(path, f"fm27-xml-aggregator/{path.relative_to(ROOT).as_posix()}")
    with ZipFile(archive) as zip_file:
        bad = zip_file.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt ZIP entry: {bad}")
    print(archive)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
