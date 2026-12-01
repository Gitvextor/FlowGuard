"""Package the application icon and installed dependency notices."""

import argparse
import importlib.metadata
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--icon", type=Path)
    parser.add_argument("--licenses", type=Path)
    args = parser.parse_args()
    if args.icon:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtWidgets import QApplication
        from app.ui.widgets import app_icon

        app = QApplication.instance() or QApplication([])
        app.processEvents()
        args.icon.parent.mkdir(parents=True, exist_ok=True)
        if not app_icon().pixmap(128, 128).save(str(args.icon), "ICO"):
            raise RuntimeError("Failed to create executable icon.")
    if args.licenses:
        records = []
        args.licenses.mkdir(parents=True, exist_ok=True)
        for distribution in importlib.metadata.distributions():
            name = distribution.metadata["Name"]
            destination = args.licenses / name
            destination.mkdir(exist_ok=True)
            copied = []
            for entry in distribution.files or []:
                lower = str(entry).lower()
                if ".dist-info/" not in lower or not any(
                    token in Path(lower).name
                    for token in ("license", "copying", "notice")
                ):
                    continue
                source = Path(distribution.locate_file(entry))
                if source.is_file():
                    target = destination / str(entry).replace("/", "_").replace(
                        "\\", "_"
                    )
                    target.write_bytes(source.read_bytes())
                    copied.append(target.name)
            records.append(
                {
                    "name": name,
                    "version": distribution.version,
                    "license_expression": distribution.metadata.get(
                        "License-Expression"
                    ),
                    "license": distribution.metadata.get("License"),
                    "files": copied,
                }
            )
        (args.licenses / "installed-packages.json").write_text(
            json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
