# FM27 XML Aggregator

[Italiano](README.md) · **English**

A local tool for combining **advanced rules and database changes** exported from the Football Manager 27 Pre-Game Editor into one XML file. It accepts any number of national, continental, or international rule sources in the Editor's XML format. It uses Python 3 and the standard library only.

**Download:** [v0.1.0 ZIP package](https://github.com/Matt7046/fm27-xml-aggregator/releases/download/v0.1.0/FM27-XML-Aggregator-v0.1.0.zip). Extract it to a folder before running a BAT launcher. Python 3 is required.

## Before merging

1. **Verify each XML independently** in the Editor. Start from a clean database each time, import one XML, save its FMF, verify all available rules, and save the FMF again. Keep the XML exported from that check.
2. Ensure the sources **do not contain colliding rules or database changes**. The tool stops when it detects the same competition or nation ID in two sources, changes to the same database field in two sources, or identical unidentifiable records. Review indirect references and created IDs manually as well; automatic collision detection is not exhaustive.
3. Work with trial copies. The aggregator never modifies the source XML files and refuses to use one of them as its output.

After merging, the Editor can verify **only the primary rule group** selected in the manifest. A successful check does not verify the other nations or groups. Test their behavior in a new game. In the Italy–Spain trial, Italy was first, the Italian rules passed 7/7 checks, and the author confirmed that C.D. Fortuna appeared in Spain's top division in game.

## Run on Windows

Double-click [Launch aggregator.bat](Launch%20aggregator.bat) for an English file picker, or [Avvia aggregatore.bat](Avvia%20aggregatore.bat) for an Italian one. Select a manifest JSON file. You can also drag a manifest onto either BAT file. **Python 3 must be installed**; the launchers look for `py -3` and then `python`.

To get started, copy the [manifest template](examples/manifest.template.json), edit the names and paths of your verified XML files, and select the manifest with the launcher. The [Italy–Spain example](examples/italy_spain_fortuna.json) also requires the mod repository in a sibling folder.

For command-line use:

```powershell
cd fm27-xml-aggregator
python -m fm27_xml_aggregator examples\italy_spain_fortuna.json
```

The tool writes an XML file and a `.report.json` containing SHA-256 hashes, source order, and record counts. To replace an existing trial from the command line, add `--overwrite`.

```powershell
python -m fm27_xml_aggregator examples\italy_spain_fortuna.json --overwrite
```

Before loading the resulting XML in the Editor, use **File → Load Database** for a clean database. Import the XML, save an FMF, verify the primary group, and save the FMF again. The aggregator produces XML; the Editor creates the FMF.

## Manifest format

Paths are resolved relative to the manifest file.

```json
{
  "format": 1,
  "primary": "italy",
  "output": "../output/merged.xml",
  "sources": [
    {"name": "italy", "path": "italy.xml", "rules": "all", "db_changes": true},
    {"name": "spain", "path": "spain.xml", "rules": "all", "db_changes": true},
    {"name": "europe", "path": "europe.xml", "rules": "all", "db_changes": true}
  ]
}
```

`primary` names the source used as the output's root; its rules come first. The remaining sources follow the manifest order. `rules` can be `"all"`, a list of zero-based indexes such as `[0, 3, 5]`, or a range such as `{"start": 0, "stop": 14}` (exclusive stop). `db_changes: false` skips database changes already supplied by another source. This helps when working from an XML that is itself aggregated, as in the [Fortuna trial manifest](examples/italy_spain_fortuna.json). For new projects, prefer separately exported and verified sources.

The tool preserves the original rule and change records, keeps the primary source's metadata and rule group, and removes any stale verification marker. It does **not** resolve cross-competition dependencies, Editor-created ID conflicts, incompatible database versions, or problems that only appear during simulation.

## Tests

```powershell
python -m unittest discover -s tests -v
```

This project is separate from `fm27-italian-youth-revolution`. The example reads that mod's XML files without modifying or publishing them.
