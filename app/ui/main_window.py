"""Native task companion with explicit demo and generation-safe background analysis."""

from __future__ import annotations
import sys
import time
import threading
from datetime import datetime
from pathlib import Path
from PyQt6.QtCore import QSettings, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QShortcut, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QFileDialog,
    QSystemTrayIcon,
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QDialogButtonBox,
    QListWidgetItem,
    QMessageBox,
)
from app.controller.base_controller import (
    FlowGuardController,
    MockClassifier,
    MockContextProvider,
    StaleContextError,
)
from app.ai import HistoryResumeAnchorGenerator, LLMActivityClassifier, LLMClient
from app.ai.activity_classifier import InsufficientTaskEvidence
from app.config.api_config import APISettings
from app.context import ContextMonitor, WindowsContextProvider
from app.core.models import ActivityState, ContextSnapshot
from app.notifications import NotificationPolicy
from app.storage.session_store import SessionStore
from .widgets import farm_art, PopupComboBox, STATE_STYLE, label, app_icon
from .settings_dialog import SettingsDialog
from .layout import DashboardLayout
from .theme import STYLE, HEN_STYLE, HEN_COLORS
from .companion import Companion

DEMO_TASK = "完成 Priority Scheduling 实验与报告"
EMPTY_TASK_HINT = "先写下一个具体任务，再开始护航。"
DEMO_STEPS = [
    ("编辑代码", "Code.exe", "scheduler.py · 编辑优先级调度逻辑"),
    ("查资料", "msedge.exe", "Priority scheduling documentation · 查阅调度算法"),
    ("看娱乐视频", "msedge.exe", "bilibili · 无关娱乐推荐"),
    ("返回代码", "Code.exe", "test_scheduler.py · 验证调度结果"),
]


class FlowGuardWindow(QMainWindow, DashboardLayout):
    snapshot_signal = pyqtSignal(object)
    monitor_error_signal = pyqtSignal(object)
    analysis_signal = pyqtSignal(object)

    def __init__(self, controller=None, *, demo=False, data_dir=None):
        super().__init__()
        self.setWindowTitle("FlowGuard · 任务护航")
        self.preferences = QSettings("FlowGuard", "FlowGuard")
        self.warm = self.preferences.value("appearance/theme", "hen") != "sage"
        self._state_color = None
        self.resize(1240, 900)
        self.setMinimumSize(820, 650)
        self._closing = self._running = self._analysis_busy = False
        self._generation = 0
        self._queued_snapshot = self._started_at = self._last_context = None
        self._elapsed = 0.0
        self._attempts = self._errors = self._retry_count = self._demo_step = 0
        self._retry_pending = False
        self._retry_window = None
        self._settings = None
        self._consented = False
        self._settings_error = ""
        self._custom_controller = controller is not None
        try:
            self._settings = APISettings.from_env()
        except (ValueError, OSError) as exc:
            self._settings_error = str(exc)
        self.live_provider = WindowsContextProvider()
        self.monitor = None
        self.notification_policy = NotificationPolicy()
        self.controller = controller or FlowGuardController(
            MockContextProvider(),
            MockClassifier(),
            SessionStore(data_dir),
            HistoryResumeAnchorGenerator(),
        )
        self._build_ui()
        self.pet = Companion(self._show_window, self._pet_context_current,
                             self.toggle_session, self.end_session)
        self.pet.set_intervals(self.reminder_page.intervals)
        self.pet.set_size(self.reminder_page.percent)
        self.pet.size_requested.connect(self.reminder_page.choose_size)
        self.reminder_page.size_changed.connect(self.pet.set_size)
        self.snapshot_signal.connect(self._handle_snapshot)
        self.monitor_error_signal.connect(self._handle_monitor_error)
        self.analysis_signal.connect(self._analysis_finished)
        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(1000)
        self.clock_timer.timeout.connect(self._refresh_clock)
        self.clock_timer.start()
        self.retry_timer = QTimer(self)
        self.retry_timer.setSingleShot(True)
        self.retry_timer.setInterval(15000)
        self.retry_timer.timeout.connect(self.retry_analysis)
        self.tray = QSystemTrayIcon(self)
        self._apply_theme()
        self.tray.setToolTip("FlowGuard · 任务护航")
        self.tray.messageClicked.connect(self._show_window)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.toggle_session)
        if demo:
            self.task_input.setText(DEMO_TASK)
        self._mode_changed()
        self._sync_controls()

    def _apply_theme(self):
        self.setStyleSheet(HEN_STYLE if self.warm else STYLE)
        self.theme_button.setText("切回鼠尾草绿" if self.warm else "试用母鸡暖色")
        self.brand_logo.setFixedSize(116 if self.warm else 42, 60 if self.warm else 44)
        if self.warm:
            self.brand_logo.setPixmap(farm_art("wing-crest").scaledToWidth(116, Qt.TransformationMode.SmoothTransformation))
        else:
            self.brand_logo.setText("F")
        self.orbit.warm = self.warm
        self.orbit.update()
        self._set_state_color(self._state_color)
        icon = app_icon(self.warm)
        self.setWindowIcon(icon)
        self.tray.setIcon(icon)

    def _toggle_theme(self):
        self.warm = not self.warm
        self.preferences.setValue("appearance/theme", "hen" if self.warm else "sage")
        self._apply_theme()

    def _set_state_color(self, original):
        self._sync_pet_bubble()
        self._state_color = original
        color = HEN_COLORS.get(original, original) if self.warm else original
        self.state_value.setStyleSheet(f"color: {color}" if color else "")

    @property
    def demo_mode(self):
        return self.mode.currentData() == "demo"

    def _mode_changed(self):
        if not hasattr(self, "privacy"):
            return
        self.demo_panel.setVisible(self.demo_mode)
        if self.demo_mode:
            self.mode_note.setText(
                "预设场景与关键词规则，不采集、不上传屏幕，也不代表模型能力。"
            )
            self.privacy.setText(
                "演示模式 · 场景为合成数据；文字轨迹保存在本机，可导出用于验收。"
            )
        else:
            self.mode_note.setText(
                "窗口稳定变化后分析 · 相同窗口不重复调用 · 低置信度不发系统提醒"
            )
            self.privacy.setText(
                "实时模式将主屏截图、任务与窗口标题发送至所选模型服务商。截图不落盘；文字轨迹保存在本机。暂停停止新采集，已发出的请求无法撤回。"
            )
        self._sync_controls()

    def use_example(self):
        self.task_input.setText(DEMO_TASK)
        self.task_input.setFocus()
        self._acknowledge(self.sample_button, "已填入，可以开始了")

    def _acknowledge(self, button, text):
        if not hasattr(button, "feedback_timer"):
            original = button.text()
            button.feedback_timer = QTimer(button)
            button.feedback_timer.setSingleShot(True)
            button.feedback_timer.timeout.connect(lambda: button.setText(original))
        button.setText(text)
        button.feedback_timer.start(2000)

    def open_settings(self):
        if self.controller.task is not None:
            self._message("请先结束当前会话，再更换模型。")
            return False
        dialog = SettingsDialog(self._settings, self)
        if self._settings_error:
            dialog.error.setText(self._settings_error)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._settings = dialog.settings
            self._consented = True
            self._settings_error = ""
            self._message("模型连接已应用。开始实时护航后才会发送截图。")
            return True
        return False

    def _message(self, text):
        self.notice.setText(text)
        self.notice.setVisible(bool(text))

    def _task_text_changed(self, text):
        if text.strip() and self.notice.text() == EMPTY_TASK_HINT:
            self._message("")

    def _sync_controls(self):
        if not hasattr(self, "export_button"):
            return
        active = self.controller.task is not None
        self.task_input.setEnabled(not active)
        self.mode.setEnabled(not active)
        self.settings_button.setEnabled(not active)
        self.sample_button.setEnabled(not active)
        self.end_button.setEnabled(active)
        self.stage_bar.setVisible(active and self.demo_mode)
        self.stage_bar.setRange(0, len(DEMO_STEPS))
        stage = (self._demo_step - 1) % len(DEMO_STEPS) + 1 if self._demo_step else 0
        self.stage_bar.setValue(stage)
        self.stage_bar.setToolTip(f"演示场景进度 {stage}/{len(DEMO_STEPS)}")
        step = self._demo_step % len(DEMO_STEPS)
        next_action = DEMO_STEPS[step][0]
        self.demo_button.setText(
            "再演一轮" if self._demo_step and step == 0 else f"下一步：{next_action}"
        )
        self.demo_button.setVisible(active and self.demo_mode)
        self.demo_button.setEnabled(self._running and not self._analysis_busy)
        # Keep the next useful action visually primary, including after a pause.
        start_style = "secondaryButton" if self._running and self.demo_mode else "primaryButton"
        if self.start_button.objectName() != start_style:
            self.start_button.setObjectName(start_style)
            self.start_button.style().unpolish(self.start_button)
            self.start_button.style().polish(self.start_button)
        self.start_button.setText(
            "暂停"
            if self._running
            else "继续护航"
            if self.controller.paused
            else "开始护航"
        )
        self.export_button.setEnabled(
            self.controller.history_store.current_directory is not None
        )
        self.correct_button.setEnabled(self.timeline.currentItem() is not None)
        self.copy_button.setEnabled(self._last_context is not None)

    def toggle_session(self):
        try:
            if self._running:
                self.controller.pause()
                self._stop_capture()
                self._persist_metrics()
                self.session_badge.setText("已暂停 · 轨迹保留")
                self._message("歇一会儿吧。轨迹已保留，回来点「继续护航」。")
            elif self.controller.paused:
                self.controller.resume()
                self._begin_capture()
            else:
                task = self.task_input.text().strip()
                if not task:
                    self.task_input.setFocus()
                    self._message(EMPTY_TASK_HINT)
                    return
                if not self.demo_mode:
                    dependency_error = self.live_provider._dependency_error()
                    if dependency_error:
                        self._message("实时监控不可用：" + dependency_error)
                        return
                    if not self._consented and not self.open_settings():
                        return
                    if not self._settings or not self._settings.is_configured:
                        self._message("请先连接模型，或选择交互演示。")
                        return
                    self.controller.classifier = LLMActivityClassifier(
                        LLMClient(self._settings)
                    )
                elif not self._custom_controller:
                    self.controller.classifier = MockClassifier()
                self.controller.start(task)
                self._elapsed = 0
                self._attempts = self._errors = self._retry_count = self._demo_step = 0
                self._last_context = None
                self.timeline.clear()
                self.orbit.set_state(None)
                self.state_value.setText("等待上下文")
                self._set_state_color(None)
                self.state_hint.setText("从第一步开始")
                self.confidence_value.setText("尚无判断")
                self.context_value.setText(
                    "演示准备就绪"
                    if self.demo_mode
                    else "切换到工作窗口，稳定后会自动分析。"
                )
                self.reason_value.setText("每个判断都会给出依据，你也可以更正它。")
                self.anchor_empty.show()
                for field in self.anchor_fields:
                    field.hide()
                self.anchor_position.setText("还没有工作轨迹")
                self.anchor_problem.setText("当前记录里没有明确的问题线索。")
                self.anchor_next.setText("从任务目标开始。")
                self.controller.history_store.set_metadata(
                    mode="demo" if self.demo_mode else "live",
                    provider="none"
                    if self.demo_mode
                    else self._settings.provider.value,
                    model="scripted-keywords"
                    if self.demo_mode
                    else self._settings.model,
                )
                self._begin_capture()
                if self.demo_mode:
                    self.advance_demo()
        except (OSError, ValueError, RuntimeError) as exc:
            if self.controller.running:
                try:
                    self.controller.pause()
                except OSError:
                    self.controller.running = False
                    self.controller.paused = True
            self._stop_capture()
            self._message(f"操作未完成：{exc}。记录已保留，可重试。")
        self._sync_controls()
        self._refresh_metrics()

    def _begin_capture(self):
        self.pet.begin(self.demo_mode, self.task_input.text())
        if not self.preferences.value("pet/visible", True, type=bool):
            self.pet.hide()
        self._generation += 1
        self._running = True
        self._started_at = time.monotonic()
        self._queued_snapshot = None
        self._message("")
        self.session_badge.setText("演示进行中" if self.demo_mode else "正在护航 · AI")
        if not self.demo_mode:
            generation = self._generation
            self.live_provider.register_own_window(int(self.winId()))
            self.monitor = ContextMonitor(
                self.live_provider,
                on_snapshot=lambda snapshot: self.snapshot_signal.emit(
                    (generation, snapshot)
                ),
                on_error=lambda error: self.monitor_error_signal.emit(
                    (generation, error)
                ),
            )
            self.monitor.start(self.controller.task)

    def _stop_capture(self):
        self.pet.status("paused", "歇一会儿。点我可以继续。")
        self._generation += 1
        self._running = False
        if self._started_at is not None:
            self._elapsed += time.monotonic() - self._started_at
        self._started_at = None
        self._queued_snapshot = None
        self.retry_timer.stop()
        self.retry_button.hide()
        self._retry_pending = False
        if self.monitor:
            self.monitor.stop(timeout=0)
            self.monitor = None

    def end_session(self):
        self._stop_capture()
        try:
            self._persist_metrics()
            self.controller.stop()
        except (OSError, ValueError, RuntimeError) as exc:
            self._message(f"会话结束未能保存：{exc}。请重试。")
            self._sync_controls()
            return
        self.session_badge.setText("本次已结束")
        self.pet.retire()
        self._message("收工了。这次的任务轨迹已保存。")
        self._sync_controls()
        self._refresh_metrics()

    def advance_demo(self):
        if not self._running or not self.demo_mode or self._analysis_busy:
            return
        _, app, title = DEMO_STEPS[self._demo_step % len(DEMO_STEPS)]
        self._demo_step += 1
        snapshot = ContextSnapshot(
            datetime.now().astimezone(), self.controller.task, app, title, b""
        )
        self._handle_snapshot((self._generation, snapshot))

    def process_once(self):
        self.advance_demo()

    def _handle_snapshot(self, payload):
        generation, snapshot = payload
        if not self._running or generation != self._generation:
            return
        identity = (snapshot.app_name, snapshot.window_title)
        if identity != self._retry_window:
            self._retry_window = identity
            self._retry_count = 0
        self.retry_timer.stop()
        self.retry_button.hide()
        if self._retry_pending:
            self._message("已采集工作窗口，正在等待模型返回结果。")
            self._retry_pending = False
        self.context_value.setText(" · ".join(identity))
        self.state_value.setText("正在分析")
        self._set_state_color(None)
        self.state_hint.setText("正在等待当前窗口的判断")
        self.reason_value.clear()
        self.confidence_value.clear()
        self.orbit.set_state(None)
        if self._analysis_busy:
            self._queued_snapshot = payload
            self.pet.status("thinking", "新窗口等待分析", caption="等待分析")
            return
        self.pet.status("thinking", f"正在分析 {snapshot.app_name}")
        self._analysis_busy = True
        self._attempts += 1
        controller_generation = self.controller.generation
        self.session_badge.setText("正在分析…")
        self._sync_controls()

        def analyze():
            try:
                result = self.controller.process_snapshot(
                    snapshot, generation=controller_generation
                )
                error = None
            except Exception as exc:
                result, error = None, exc
            if not self._closing:
                self.analysis_signal.emit((generation, result, error))

        threading.Thread(target=analyze, name="FlowGuardAnalysis", daemon=True).start()

    def _analysis_finished(self, payload):
        generation, result, error = payload
        self._analysis_busy = False
        if self._closing:
            return
        if self._running and generation == self._generation:
            if isinstance(error, InsufficientTaskEvidence):
                self._retry_count = 0
                self.retry_timer.stop()
                self.state_value.setText("判断待定")
                self.state_hint.setText("还不能确认这个窗口与当前任务的关系")
                self.confidence_value.clear()
                self.reason_value.setText(str(error))
                self.session_badge.setText("证据不足")
                self._message("已分析当前窗口。打开具体内容后，可重试判断。")
                self.retry_button.setText("重试当前窗口")
                self.retry_button.setEnabled(True)
                self.retry_button.setVisible(not self.demo_mode)
                self.pet.status("waiting", "画面线索不足", caption="判断待定")
            elif error is not None and not isinstance(error, StaleContextError):
                self._errors += 1
                self._retry_count += 1
                self.state_value.setText("暂不可用")
                self._set_state_color("#68756C")
                self.orbit.set_state(None)
                self.confidence_value.setText("本次未产生有效判断")
                self.session_badge.setText("分析未完成")
                detail = str(error)
                network_error = any(word in detail.lower() for word in (
                    "eof", "timeout", "timed out", "超时", "connection", "connecterror",
                    "disconnected", "temporarily unavailable", "http 503", "503 unavailable",
                ))
                self.state_hint.setText("模型连接中断，当前窗口尚未分类" if network_error else "当前窗口尚未分类")
                self.pet.status("error", "点我打开工作台查看原因。", caption="连接异常" if network_error else "分析失败")
                if "unexpected_eof_while_reading" in detail.lower():
                    detail = ("TLS 加密连接提前关闭，未收到完整响应。"
                              "错误信息无法确定是网络、代理还是服务端关闭了连接。"
                              "\n技术信息：" + detail)
                self.reason_value.setText(detail)
                self.retry_button.setEnabled(True)
                self.retry_button.setText("重试当前窗口")
                self.retry_button.setVisible(not self.demo_mode)
                if network_error and not self.demo_mode and self._retry_count <= 2:
                    delay = 5 if self._retry_count == 1 else 15
                    self.retry_timer.start(delay * 1000)
                    self._message(f"连接暂不可用，{delay} 秒后重新采集当前窗口。")
                else:
                    self._message("本次分析未完成。可以重试，或切换窗口后再继续。")
            elif result is not None:
                self._retry_count = 0
                self.retry_timer.stop()
                self.retry_button.hide()
                try:
                    self._update_state(*result)
                except (OSError, ValueError, RuntimeError) as exc:
                    self._message(
                        f"读取轨迹失败：{exc}。本次判断已保存，请检查存储目录。"
                    )
        queued = self._queued_snapshot
        self._queued_snapshot = None
        if queued and self._running:
            self._handle_snapshot(queued)
        self._sync_controls()
        self._refresh_metrics()

    def retry_analysis(self):
        if self._running and self.monitor is not None and not self._retry_pending:
            self._retry_pending = True
            self.retry_timer.stop()
            self.monitor.request_retry()
            self.retry_button.setText("已接收重试 · 等待工作窗口")
            self.retry_button.setEnabled(False)
            self.session_badge.setText("等待工作窗口")
            self.state_value.setText("等待重新采集")
            self.state_hint.setText("请切回要分析的窗口，停留片刻。")
            self.pet.status("waiting", "重试已接收，请切回工作窗口", caption="等待重试")
            self._message("重试已接收。请切回报告或其他工作窗口，窗口稳定后会自动分析。")

    def _handle_monitor_error(self, payload):
        generation, error = payload
        if self._running and generation == self._generation:
            if self._retry_pending:
                self._retry_pending = False
                self.retry_button.setEnabled(True)
                self.retry_button.setText("重试当前窗口")
                self.state_value.setText("采集失败")
                self.state_hint.setText("采集工作窗口时发生错误")
                self.reason_value.setText(str(error))
            self.session_badge.setText("采集暂不可用")
            self.pet.status("error", "采集失败。点我打开工作台查看原因。", caption="采集失败")
            self._message(f"无法采集当前窗口：{error}。窗口可用后自动重试。")

    def _update_state(self, context, result, anchor):
        self._last_context = context
        if self._queued_snapshot is None:
            if result.state is ActivityState.DISTRACTION and (self.demo_mode or result.confidence >= 0.75):
                self.pet.status("alert", "可能偏航了。这个页面与任务有关吗？", level=1)
            elif result.state is ActivityState.NECESSARY_DETOUR:
                self.pet.status("detour", "必要绕路 · 正在为任务查资料或做准备")
            elif result.state is ActivityState.MAIN_TASK:
                self.pet.status("return", "主任务 · 工作位置已记下")
            else:
                self.pet.status("waiting", "线索不足 · 可以更正判断", caption="判断待定")
        state_text, color, hint = STATE_STYLE[result.state]
        self.state_value.setText(state_text)
        self._set_state_color(color)
        self.state_hint.clear()
        self.orbit.set_state(result.state)
        self.confidence_value.setText(
            "预设演示 · 非模型结果"
            if self.demo_mode
            else f"模型置信度 {result.confidence:.0%}"
            + (" · 证据有限，不发提醒" if result.confidence < 0.75 else "")
        )
        self.context_value.setText(f"{context.app_name} · {context.window_title}")
        self.reason_value.setText(result.task_relation or result.reason)
        self.session_badge.setText("演示进行中" if self.demo_mode else "正在护航 · AI")
        self._set_anchor(anchor)
        self._refresh_timeline()
        if result.state is ActivityState.DISTRACTION:
            self._message(
                "演示：这次切换可能偏离目标。准备好时，按右侧线索继续。"
                if self.demo_mode
                else "这次切换可能偏离目标。你可以更正判断，也可以按恢复线索继续。"
            )
        else:
            self._message("")
        if self.notification_policy.should_notify(result, live=not self.demo_mode):
            if (
                QSystemTrayIcon.isSystemTrayAvailable()
                and QSystemTrayIcon.supportsMessages()
            ):
                self.tray.showMessage(
                    "FlowGuard · 给回来留一条线索",
                    "准备好时回到工作台，查看恢复线索。",
                    QSystemTrayIcon.MessageIcon.Information,
                    6000,
                )

    def _set_anchor(self, anchor):
        self.anchor_empty.hide()
        for field in self.anchor_fields:
            field.show()
        self.anchor_position.setText(anchor.last_position)
        self.anchor_problem.setText(anchor.current_problem)
        self.anchor_next.setText(anchor.next_step)

    def _refresh_timeline(self):
        events = self.controller.history_store.get_events()
        selected = self.timeline.currentItem()
        selected_index = selected.data(Qt.ItemDataRole.UserRole) if selected else None
        self.timeline.clear()
        for index in range(len(events) - 1, max(-1, len(events) - 51), -1):
            event = events[index]
            stamp = event.timestamp.astimezone().strftime("%H:%M:%S")
            state_text, _, _ = STATE_STYLE[event.state]
            item = QListWidgetItem(
                f"{stamp}    ●    {state_text}          {event.app_name} · {event.window_title[:100]}\n{event.judgment_details}"
            )
            item.setData(Qt.ItemDataRole.UserRole, index)
            item.setToolTip(f"{event.app_name} · {event.window_title}\n{event.judgment_details}")
            self.timeline.addItem(item)
            if index == selected_index:
                self.timeline.setCurrentItem(item)
        self.empty_hint.setVisible(not events)

    def _active_seconds(self):
        return self._elapsed + (
            time.monotonic() - self._started_at if self._started_at is not None else 0
        )

    def _refresh_clock(self):
        seconds = int(self._active_seconds())
        self.elapsed_value.setText(
            f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}"
            if seconds >= 3600
            else f"{seconds // 60:02}:{seconds % 60:02}"
        )

        if self.pages.currentIndex() == 1:
            self.stats_page.values[0].setText(self.elapsed_value.text())

    def _refresh_metrics(self):
        self._refresh_clock()
        try:
            events = self.controller.history_store.get_events()
        except (OSError, ValueError) as exc:
            self._message(f"读取会话失败：{exc}")
            return
        self.event_value.setText(str(len(events)))
        self.detour_value.setText(
            str(sum(e.state is ActivityState.NECESSARY_DETOUR for e in events))
        )
        self.error_value.setText(str(self._errors))
        drift = sum(e.state is ActivityState.DISTRACTION for e in events)
        self.drift_value.setText(str(drift))
        self.focus_value.setText(f"{(len(events)-drift)/len(events):.0%}" if events else "—")
        self.empty_hint.setVisible(not events)
        if self.pages.currentIndex() == 1:
            self.stats_page.update_counts(
                self.task_input.text() if self.controller.history_store.current_directory else "",
                self.elapsed_value.text(), events, drift, self._errors,
            )
        elif self.pages.currentIndex() == 2:
            self.history_page.refresh()

    def _persist_metrics(self):
        if self.controller.history_store.current_directory:
            self.controller.history_store.set_metadata(
                active_seconds=round(self._active_seconds(), 2),
                analysis_attempts=self._attempts,
                analysis_errors=self._errors,
            )

    def copy_anchor(self):
        QApplication.clipboard().setText(
            "\n".join(
                [
                    "上次做到：" + self.anchor_position.text(),
                    "已知线索：" + self.anchor_problem.text(),
                    "下一步：" + self.anchor_next.text(),
                ]
            )
        )
        self._acknowledge(self.copy_button, "已复制 ✓")

    def export_session(self):
        destination, _ = QFileDialog.getSaveFileName(
            self,
            "导出任务记录",
            str(Path.home() / "FlowGuard-session.json"),
            "JSON (*.json)",
        )
        if not destination:
            return
        try:
            self._persist_metrics()
            path = self.controller.history_store.export(destination)
            self._message(f"已导出：{path}。文件包含任务与窗口标题，请按需分享。")
        except (OSError, ValueError, RuntimeError) as exc:
            self._message(f"导出未完成：{exc}")

    def correct_selected(self):
        item = self.timeline.currentItem()
        if item is None:
            return
        index = item.data(Qt.ItemDataRole.UserRole)
        dialog = QDialog(self)
        dialog.setWindowTitle("更正判断 · FlowGuard")
        dialog.setMinimumWidth(420)
        layout = QVBoxLayout(dialog)
        layout.addWidget(label("你的意图，由你说了算。", "dialogTitle"))
        form = QFormLayout()
        state = PopupComboBox()
        for value, (text, _, _) in STATE_STYLE.items():
            state.addItem(text, value)
        try:
            events = self.controller.history_store.get_events()
        except (OSError, ValueError) as exc:
            self._message(f"读取记录失败：{exc}")
            return
        if not 0 <= index < len(events):
            self._message("所选记录已不可用，请重新选择。")
            return
        state.setCurrentIndex(list(STATE_STYLE).index(events[index].state))
        reason = QLineEdit()
        reason.setPlaceholderText("这一步与任务有什么关系？")
        reason.setMaxLength(500)
        form.addRow("实际状态", state)
        form.addRow("更正理由", reason)
        layout.addLayout(form)
        error = label("", "error", wrap=True)
        layout.addWidget(error)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("保存更正")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        layout.addWidget(buttons)
        buttons.rejected.connect(dialog.reject)

        def save():
            try:
                self.controller.history_store.correct_event(
                    index, state.currentData(), reason.text()
                )
            except (OSError, ValueError, RuntimeError) as exc:
                error.setText(str(exc))
                return
            dialog.accept()

        buttons.accepted.connect(save)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                self._refresh_timeline()
                events = self.controller.history_store.get_events()
                self._set_anchor(
                    self.controller.resume_generator.generate(
                        self.task_input.text().strip(), events
                    )
                )
            except (OSError, ValueError, RuntimeError) as exc:
                self._message(f"更正已保存，刷新失败：{exc}")
                return
            if index == len(events) - 1:
                if self._running:
                    self.pet.status("waiting", "已按你的更正更新判断", caption="已更正")
                text, color, hint = STATE_STYLE[events[index].state]
                self.state_value.setText(text)
                self._set_state_color(color)
                self.state_hint.clear()
                self.orbit.set_state(events[index].state)
                self.confidence_value.setText("用户更正 · 已保留原始判断")
                self.reason_value.setText(events[index].summary)
            self._message("已更正。原始判断与理由均保留在导出记录中；不会训练模型。")
            self._refresh_metrics()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "anchor_card"):
            compact = self.width() < 1000
            self.sidebar.setVisible(not compact)
            self.page_picker.setVisible(compact)
            if compact != getattr(self, "_compact", None):
                self._compact = compact
                self.main_row.removeWidget(self.anchor_card)
                self.main_row.addWidget(
                    self.anchor_card, 1 if compact else 0, 0 if compact else 1
                )
                self.main_row.setColumnStretch(1, 0 if compact else 1)

    def _show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _pet_context_current(self):
        if not self._running or self._analysis_busy or self._last_context is None:
            return False
        if self.demo_mode:
            return True
        window = self.live_provider.get_foreground_window()
        return (window.available and not window.is_self and
                (window.app_name, window.window_title) ==
                (self._last_context.app_name, self._last_context.window_title))

    def closeEvent(self, event):
        if self.controller.task is not None:
            box = QMessageBox(self)
            box.setWindowTitle("FlowGuard · 任务尚未结束")
            box.setText("收起工作台并保留桌宠，还是结束本次任务？")
            keep = box.addButton("最小化，保留任务", QMessageBox.ButtonRole.AcceptRole)
            finish = box.addButton("结束任务并退出", QMessageBox.ButtonRole.DestructiveRole)
            box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(keep)
            box.exec()
            if box.clickedButton() is not finish:
                event.ignore()
                if box.clickedButton() is keep:
                    self.showMinimized()
                return
        self._stop_capture()
        try:
            self._persist_metrics()
            self.controller.stop()
        except (OSError, ValueError, RuntimeError) as exc:
            self._message(f"保存失败：{exc}。请修复存储位置后再关闭。")
            event.ignore()
            return
        self._closing = True
        self.pet.retire()
        self.tray.hide()
        event.accept()


def launch(*, demo=False, data_dir=None):
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("FlowGuard")
    app.setStyle("Fusion")
    try:
        window = FlowGuardWindow(demo=demo, data_dir=data_dir)
    except (OSError, ValueError) as exc:
        QMessageBox.critical(
            None, "FlowGuard 无法启动", f"请检查会话存储目录是否可写。\n{exc}"
        )
        return 1
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(launch())
