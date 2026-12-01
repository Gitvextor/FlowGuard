import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QLineEdit,
    QDialogButtonBox,
)
from app.ui.main_window import FlowGuardWindow, DEMO_TASK
from app.ui.settings_dialog import SettingsDialog
from app.controller.base_controller import (
    MockClassifier,
)
from app.core.models import ContextSnapshot
from datetime import datetime

APP = QApplication.instance() or QApplication([])
APP.setStyle("Fusion")


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.window = FlowGuardWindow(data_dir=Path(self.temp.name) / "sessions")
        self.window.show()
        APP.processEvents()

    def tearDown(self):
        self.window.close()
        APP.processEvents()
        self.temp.cleanup()

    def wait_analysis(self):
        deadline = time.monotonic() + 3
        while self.window._analysis_busy and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertFalse(self.window._analysis_busy)
        APP.processEvents()

    def start(self):
        self.window.task_input.setText(DEMO_TASK)
        QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
        self.wait_analysis()

    def test_empty_task_has_visible_validation_and_no_session(self):
        QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
        self.assertIn("具体任务", self.window.notice.text())
        self.assertIsNone(self.window.controller.task)

    def test_four_step_demo_pause_resume_end_and_export(self):
        with patch.object(
            self.window.live_provider,
            "capture",
            side_effect=AssertionError("demo must not capture"),
        ):
            self.start()
            self.assertEqual(self.window.state_value.text(), "主任务")
            directory = self.window.controller.history_store.session_dir
            QTest.mouseClick(self.window.demo_button, Qt.MouseButton.LeftButton)
            self.wait_analysis()
            self.assertEqual(self.window.state_value.text(), "必要绕路")
            QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
            paused = self.window._active_seconds()
            QTest.qWait(50)
            self.assertEqual(paused, self.window._active_seconds())
            self.assertEqual(self.window.timeline.count(), 2)
            QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
            self.assertEqual(
                self.window.controller.history_store.session_dir, directory
            )
            QTest.mouseClick(self.window.demo_button, Qt.MouseButton.LeftButton)
            self.wait_analysis()
            self.assertEqual(self.window.state_value.text(), "可能偏航")
            self.assertNotIn("bilibili", self.window.anchor_position.text())
            QTest.mouseClick(self.window.demo_button, Qt.MouseButton.LeftButton)
            self.wait_analysis()
            self.assertEqual(self.window.state_value.text(), "主任务")
            QTest.mouseClick(self.window.end_button, Qt.MouseButton.LeftButton)
            self.assertEqual(self.window.timeline.count(), 4)
            self.assertFalse(self.window._running)
            self.assertTrue(self.window.export_button.isEnabled())
            destination = Path(self.temp.name) / "export.json"
            with patch(
                "app.ui.main_window.QFileDialog.getSaveFileName",
                return_value=(str(destination), "JSON"),
            ):
                QTest.mouseClick(self.window.export_button, Qt.MouseButton.LeftButton)
            self.assertTrue(destination.exists())

    def test_restart_clears_previous_visuals_and_queued_monitor_event(self):
        self.start()
        old = self.window._generation
        self.window.end_session()
        self.window.task_input.setText("New task")
        self.window.toggle_session()
        self.wait_analysis()
        self.window._handle_snapshot(
            (
                old,
                ContextSnapshot(
                    datetime.now().astimezone(), DEMO_TASK, "old.exe", "old", b""
                ),
            )
        )
        self.assertEqual(self.window.timeline.count(), 1)
        self.assertNotIn("old.exe", self.window.context_value.text())

    def test_slow_network_does_not_block_pause(self):
        entered, release = threading.Event(), threading.Event()

        class SlowClassifier:
            def classify(self, context):
                entered.set()
                release.wait(3)
                return MockClassifier().classify(context)

        self.window._custom_controller = True
        self.window.controller.classifier = SlowClassifier()
        self.window.task_input.setText(DEMO_TASK)
        QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
        self.assertTrue(entered.wait(2))
        start = time.monotonic()
        QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
        self.assertLess(time.monotonic() - start, 0.5)
        self.assertTrue(self.window.controller.paused)
        release.set()
        self.wait_analysis()
        self.assertEqual(self.window.timeline.count(), 0)

    def test_error_is_visible_and_not_recorded_as_distraction(self):
        class FailingClassifier:
            def classify(self, context):
                raise RuntimeError("Network timeout")

        self.window._custom_controller = True
        self.window.controller.classifier = FailingClassifier()
        self.start()
        self.assertEqual(self.window.state_value.text(), "暂不可用")
        self.assertEqual(self.window.timeline.count(), 0)
        self.assertEqual(self.window.error_value.text(), "1")

    def test_correction_dialog_saves_auditable_reason(self):
        self.start()
        self.window.timeline.setCurrentRow(0)

        def fill_dialog():
            dialog = APP.activeModalWidget()
            dialog.findChild(QComboBox).setCurrentIndex(1)
            dialog.findChild(QLineEdit).setText("Checking supporting material")
            button = dialog.findChild(QDialogButtonBox).button(
                QDialogButtonBox.StandardButton.Save
            )
            QTest.mouseClick(button, Qt.MouseButton.LeftButton)

        QTimer.singleShot(20, fill_dialog)
        QTest.mouseClick(self.window.correct_button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.window.detour_value.text(), "1")
        self.assertIn("用户更正", self.window.confidence_value.text())

    def test_plain_text_context_is_not_interpreted_as_markup(self):
        self.assertEqual(
            self.window.context_value.textFormat(), Qt.TextFormat.PlainText
        )
        self.assertEqual(self.window.anchor_next.textFormat(), Qt.TextFormat.PlainText)

    def test_long_task_remains_usable_in_small_window(self):
        self.window.resize(820, 650)
        self.window.task_input.setText("任务" * 250)
        QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
        self.wait_analysis()
        self.assertTrue(self.window.start_button.isVisible())
        self.assertEqual(self.window.task_input.maxLength(), 500)


class SettingsTests(unittest.TestCase):
    def test_missing_consent_cannot_enable_live_mode(self):
        dialog = SettingsDialog()
        dialog.key.setText("test-key")
        dialog._save()
        self.assertIsNone(dialog.settings)
        self.assertIn("确认", dialog.error.text())
        dialog.close()

    def test_provider_change_clears_key(self):
        dialog = SettingsDialog()
        dialog.key.setText("do-not-send-to-another-provider")
        dialog.provider.setCurrentText("gemini")
        self.assertEqual(dialog.key.text(), "")
        self.assertEqual(dialog.model.text(), "gemini-2.5-flash")
        dialog.close()


if __name__ == "__main__":
    unittest.main()
