import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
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
        if self.window.controller.task is not None:
            self.window.end_session()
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
        self.window.task_input.setText("   ")
        self.assertTrue(self.window.notice.isVisible())
        QTest.mouseClick(self.window.sample_button, Qt.MouseButton.LeftButton)
        self.assertFalse(self.window.notice.isVisible())

    def test_typing_clears_only_the_empty_task_notice(self):
        self.window.toggle_session()
        QTest.keyClicks(self.window.task_input, "Read")
        self.assertFalse(self.window.notice.isVisible())
        self.window._message("已导出文件")
        self.window.task_input.setText("复核报告")
        self.assertTrue(self.window.notice.isVisible())
        self.assertEqual(self.window.notice.text(), "已导出文件")

    def test_four_step_demo_pause_resume_end_and_export(self):
        with patch.object(
            self.window.live_provider,
            "capture",
            side_effect=AssertionError("demo must not capture"),
        ):
            self.start()
            self.assertEqual(self.window.state_value.text(), "主任务")
            directory = self.window.controller.history_store.session_dir
            self.assertEqual(self.window.demo_button.text(), "下一步：查资料")
            self.assertEqual(self.window.start_button.objectName(), "secondaryButton")
            QTest.mouseClick(self.window.demo_button, Qt.MouseButton.LeftButton)
            self.wait_analysis()
            self.assertEqual(self.window.state_value.text(), "必要绕路")
            QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
            paused = self.window._active_seconds()
            QTest.qWait(50)
            self.assertEqual(paused, self.window._active_seconds())
            self.assertEqual(self.window.timeline.count(), 2)
            self.assertFalse(self.window.demo_button.isEnabled())
            self.assertEqual(self.window.demo_button.text(), "下一步：看娱乐视频")
            QTest.mouseClick(self.window.start_button, Qt.MouseButton.LeftButton)
            self.assertEqual(
                self.window.controller.history_store.session_dir, directory
            )
            QTest.mouseClick(self.window.demo_button, Qt.MouseButton.LeftButton)
            self.wait_analysis()
            self.assertEqual(self.window.state_value.text(), "可能偏航")
            self.assertNotIn("bilibili", self.window.anchor_position.text())
            self.assertEqual(self.window.demo_button.text(), "下一步：返回代码")
            QTest.mouseClick(self.window.demo_button, Qt.MouseButton.LeftButton)
            self.wait_analysis()
            self.assertEqual(self.window.state_value.text(), "主任务")
            self.assertEqual(self.window.demo_button.text(), "再演一轮")
            self.assertIn("scheduler.py · 编辑", self.window.anchor_position.text())
            self.assertIn("查阅调度算法", self.window.anchor_problem.text())
            self.assertIn("已回到「test_scheduler.py", self.window.anchor_next.text())
            self.assertNotIn("关键词", self.window.anchor_problem.text())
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

    def test_retry_click_acknowledges_wait_and_blocks_duplicate_requests(self):
        self.start()
        monitor = Mock()
        self.window.monitor = monitor
        button = self.window.retry_button
        button.show()
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.window.session_badge.text(), "等待工作窗口")
        self.assertFalse(button.isEnabled())
        self.window.retry_analysis()
        monitor.request_retry.assert_called_once()
        self.window.advance_demo()
        self.wait_analysis()
        self.assertFalse(self.window._retry_pending)
        self.assertTrue(button.isHidden())

    def test_pet_stays_visible_and_escalation_can_be_dismissed(self):
        self.start()
        pet = self.window.pet
        self.window.showMinimized()
        APP.processEvents()
        self.assertTrue(pet.isVisible())
        for _ in range(2):
            self.window.advance_demo()
            self.wait_analysis()
        self.assertEqual((pet.level, pet.warning.interval()), (1, 10000))
        pet.dashboard.click()
        pet.still_current = lambda: False
        pet.escalate()
        self.assertEqual(pet.level, 1)
        self.assertTrue(pet.warning.isActive())
        self.assertTrue(pet.caption.isHidden())
        pet.still_current = lambda: True
        pet.escalate()
        self.assertEqual(pet.level, 2)
        pet.escalate()
        self.assertEqual(pet.level, 3)
        self.assertFalse(pet.warning.isActive())
        pet.dismiss.click()
        self.assertEqual(pet.level, 0)
        self.window.advance_demo()
        self.wait_analysis()
        self.assertEqual(pet.bird.pose, "return")
        pet.bird.clicked.emit()
        self.assertTrue(pet.pause.isVisible())
        pet.pause.click()
        self.assertEqual(pet.bird.pose, "paused")
        self.assertEqual(pet.pause.text(), "继续")
        pet.pause.click()
        self.assertTrue(self.window._running)
        pet.bird.clicked.emit()
        pet.dashboard.click()
        self.assertFalse(self.window.isMinimized())
        pet.finish.click()
        self.assertFalse(pet.isVisible())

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
        self.assertEqual(dialog.model.text(), "gemini-3.5-flash-lite")
        dialog.close()


if __name__ == "__main__":
    unittest.main()
