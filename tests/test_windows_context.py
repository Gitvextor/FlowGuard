import unittest
from unittest.mock import Mock, patch

from app.context.windows_context import (
    SelfWindowExcludedError,
    ForegroundWindowInfo,
    WindowsContextProvider,
    get_foreground_window_handle,
    get_process_name,
    get_window_process_id,
    get_window_title,
)
from app.core import ContextSnapshot


class WindowsContextProviderTests(unittest.TestCase):
    def setUp(self):
        self.monitor_patch = patch("app.context.windows_context.win32api")
        self.monitors = self.monitor_patch.start()
        self.addCleanup(self.monitor_patch.stop)
        self.monitors.GetMonitorInfo.return_value = {"Flags": 1}
        self.screenshot = Mock()
        self.screenshot.capture_primary_screen.return_value = b"\xff\xd8demo"

    def _provider(self, own_pid=999):
        return WindowsContextProvider(self.screenshot, own_pid=own_pid)

    @patch("app.context.windows_context.psutil")
    @patch("app.context.windows_context.win32process")
    @patch("app.context.windows_context.win32gui")
    def test_reads_foreground_app_title_and_process(self, gui, process, psutil):
        gui.GetForegroundWindow.return_value = 101
        gui.GetWindowText.return_value = "scheduler.py - Visual Studio Code"
        process.GetWindowThreadProcessId.return_value = (7, 202)
        psutil.Process.return_value.name.return_value = "Code.exe"

        info = self._provider().get_foreground_window()

        self.assertTrue(info.available)
        self.assertEqual(info.hwnd, 101)
        self.assertEqual(info.pid, 202)
        self.assertEqual(info.app_name, "Code.exe")
        self.assertEqual(info.window_title, "scheduler.py - Visual Studio Code")
        self.assertFalse(info.is_self)

    @patch("app.context.windows_context.psutil")
    @patch("app.context.windows_context.win32process")
    @patch("app.context.windows_context.win32gui")
    def test_only_exact_pid_is_self_not_every_python_process(
        self, gui, process, psutil
    ):
        gui.GetForegroundWindow.return_value = 55
        gui.GetWindowText.return_value = "student_script.py"
        process.GetWindowThreadProcessId.return_value = (1, 444)
        psutil.Process.return_value.name.return_value = "python.exe"

        info = self._provider(own_pid=999).get_foreground_window()

        self.assertEqual(info.app_name, "python.exe")
        self.assertFalse(info.is_self)

    @patch("app.context.windows_context.psutil")
    @patch("app.context.windows_context.win32process")
    @patch("app.context.windows_context.win32gui")
    def test_own_pid_is_excluded_and_never_screenshotted(self, gui, process, psutil):
        gui.GetForegroundWindow.return_value = 66
        gui.GetWindowText.return_value = "FlowGuard"
        process.GetWindowThreadProcessId.return_value = (1, 999)
        psutil.Process.return_value.name.return_value = "python.exe"
        provider = self._provider(own_pid=999)
        info = provider.get_foreground_window()

        self.assertTrue(info.is_self)
        with self.assertRaises(SelfWindowExcludedError):
            provider.capture("Finish assignment", window_info=info)
        self.screenshot.capture_primary_screen.assert_not_called()

    @patch("app.context.windows_context.win32gui")
    def test_missing_foreground_window_is_safe(self, gui):
        gui.GetForegroundWindow.return_value = 0

        info = self._provider().get_foreground_window()

        self.assertFalse(info.available)
        self.assertEqual(info.app_name, "Unknown")
        self.assertEqual(info.window_title, "")

    @patch("app.context.windows_context.win32gui")
    def test_win32_error_is_returned_as_data(self, gui):
        gui.GetForegroundWindow.side_effect = RuntimeError("desktop unavailable")

        info = self._provider().get_foreground_window()

        self.assertFalse(info.available)
        self.assertIn("desktop unavailable", info.error)

    def test_capture_uses_shared_model_and_existing_screenshot_provider(self):
        provider = self._provider()
        info = ForegroundWindowInfo(
            101, 202, "msedge.exe", "Priority scheduling - Search"
        )
        provider.get_foreground_window = Mock(return_value=info)

        snapshot = provider.capture("Finish scheduling lab", window_info=info)

        self.assertIsInstance(snapshot, ContextSnapshot)
        self.assertEqual(snapshot.app_name, "msedge.exe")
        self.assertEqual(snapshot.screenshot, b"\xff\xd8demo")
        self.screenshot.capture_primary_screen.assert_called_once_with()

    def test_secondary_monitor_never_sends_unrelated_primary_screen(self):
        provider = self._provider()
        info = ForegroundWindowInfo(101, 202, "Code.exe", "tests.py")
        provider.get_foreground_window = Mock(return_value=info)
        self.monitors.GetMonitorInfo.return_value = {"Flags": 0}
        with self.assertRaisesRegex(RuntimeError, "主显示器"):
            provider.capture("Write tests", window_info=info)
        self.screenshot.capture_primary_screen.assert_not_called()

    def test_move_to_secondary_during_capture_discards_image(self):
        provider = self._provider()
        info = ForegroundWindowInfo(101, 202, "Code.exe", "tests.py")
        provider.get_foreground_window = Mock(return_value=info)
        self.monitors.GetMonitorInfo.side_effect = [{"Flags": 1}, {"Flags": 0}]
        with self.assertRaisesRegex(RuntimeError, "主显示器"):
            provider.capture("Write tests", window_info=info)

    def test_window_changed_during_screenshot_is_discarded(self):
        provider = self._provider()
        before = ForegroundWindowInfo(101, 202, "Code.exe", "tests.py")
        after = ForegroundWindowInfo(102, 203, "msedge.exe", "Unrelated page")
        provider.get_foreground_window = Mock(side_effect=[before, after])
        with self.assertRaises(RuntimeError):
            provider.capture("Write tests", window_info=before)

    @patch("app.context.windows_context.psutil")
    @patch("app.context.windows_context.win32process")
    @patch("app.context.windows_context.win32gui")
    def test_public_win32_helpers_have_safe_fallbacks(self, gui, process, psutil):
        gui.GetForegroundWindow.return_value = 101
        gui.GetWindowText.return_value = ""
        process.GetWindowThreadProcessId.return_value = (7, 202)
        psutil.Process.return_value.name.return_value = "Code.exe"

        self.assertEqual(get_foreground_window_handle(), 101)
        self.assertEqual(get_window_title(101), "Unknown Window")
        self.assertEqual(get_window_process_id(101), 202)
        self.assertEqual(get_process_name(202), "Code.exe")


if __name__ == "__main__":
    unittest.main()
