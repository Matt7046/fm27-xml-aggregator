"""Small bilingual file-picker launcher for the command-line aggregator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import AggregationError, ExistingOutputError, build


MESSAGES = {
    "it": {
        "window": "Aggregatore XML FM27",
        "pick": "Scegli il manifest JSON",
        "manifest": "Manifest JSON",
        "overwrite_title": "File di prova già presente",
        "overwrite": "L'XML o il report esiste già. Vuoi sostituirlo?",
        "error_title": "Unione non riuscita",
        "error": "Impossibile creare l'XML:\n\n{error}",
        "success_title": "XML creato",
        "success": (
            "XML: {output}\n\nRegole: {rules}\nModifiche al database: {changes}"
            "\n\nL'Editor verifica soltanto il gruppo principale. "
            "Verifica ogni fonte separatamente prima dell'unione."
        ),
    },
    "en": {
        "window": "FM27 XML Aggregator",
        "pick": "Select the JSON manifest",
        "manifest": "JSON manifest",
        "overwrite_title": "Trial output already exists",
        "overwrite": "The XML or report already exists. Replace it?",
        "error_title": "Merge failed",
        "error": "Could not create the XML:\n\n{error}",
        "success_title": "XML created",
        "success": (
            "XML: {output}\n\nRules: {rules}\nDatabase changes: {changes}"
            "\n\nThe Editor verifies only the primary group. "
            "Verify every source separately before merging."
        ),
    },
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FM27 XML Aggregator file picker")
    parser.add_argument("manifest", nargs="?", type=Path)
    parser.add_argument("--lang", choices=("it", "en"), default="en")
    args = parser.parse_args(argv)
    strings = MESSAGES[args.lang]

    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except ImportError as error:
        print(f"Tkinter is required for the graphical launcher: {error}", file=sys.stderr)
        return 1

    root = tk.Tk()
    root.withdraw()
    root.title(strings["window"])
    try:
        if args.manifest is None:
            initial = Path(__file__).resolve().parent.parent / "examples"
            chosen = filedialog.askopenfilename(
                parent=root,
                title=strings["pick"],
                initialdir=str(initial),
                filetypes=[(strings["manifest"], "*.json"), ("All files", "*.*")],
            )
            if not chosen:
                return 0
            manifest = Path(chosen)
        else:
            manifest = args.manifest
        try:
            report = build(manifest)
        except ExistingOutputError:
            if not messagebox.askyesno(
                strings["overwrite_title"], strings["overwrite"], parent=root
            ):
                return 0
            report = build(manifest, overwrite=True)
        except (AggregationError, OSError, ValueError, json.JSONDecodeError) as error:
            messagebox.showerror(
                strings["error_title"], strings["error"].format(error=error), parent=root
            )
            return 1
        messagebox.showinfo(
            strings["success_title"],
            strings["success"].format(
                output=report["output"],
                rules=report["advanced_rules"],
                changes=report["database_changes"],
            ),
            parent=root,
        )
        return 0
    except (AggregationError, OSError, ValueError, json.JSONDecodeError) as error:
        messagebox.showerror(
            strings["error_title"], strings["error"].format(error=error), parent=root
        )
        return 1
    finally:
        root.destroy()


if __name__ == "__main__":
    raise SystemExit(main())
