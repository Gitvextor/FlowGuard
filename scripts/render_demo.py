"""Render the real Qt widgets with synthetic data for visual regression review."""

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from app.ui.main_window import FlowGuardWindow


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    for font in ["msyh.ttc", "msyhbd.ttc", "segoeui.ttf", "segoeuib.ttf"]:
        path = Path("C:/Windows/Fonts") / font
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    with tempfile.TemporaryDirectory() as directory:
        window = FlowGuardWindow(demo=True, data_dir=directory)
        window.resize(1240, 1000)
        window.show()
        app.processEvents()
        window.grab().save(str(args.output / "01-ready.png"))
        QTest.mouseClick(window.start_button, Qt.MouseButton.LeftButton)
        for step in range(4):
            deadline = time.monotonic() + 3
            while window._analysis_busy and time.monotonic() < deadline:
                QTest.qWait(10)
            if window._analysis_busy:
                raise RuntimeError("Demo analysis did not finish.")
            app.processEvents()
            window.grab().save(str(args.output / f"0{step + 2}-state.png"))
            if step < 3:
                QTest.mouseClick(window.demo_button, Qt.MouseButton.LeftButton)
        window.resize(820, 650)
        app.processEvents()
        window.grab().save(str(args.output / "06-compact.png"))
        window.end_session()
        window.controller.history_store.export(args.output / "demo-session.json")
        window.close()
    print("QT DEMO RENDER: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
