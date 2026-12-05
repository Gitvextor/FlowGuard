"""Visual hierarchy of the native FlowGuard workspace."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLineEdit,
    QComboBox,
    QListWidget,
    QScrollArea,
    QPushButton,
)
from .widgets import label, card, Orbit


class DashboardLayout:
    def _button(self, text, callback, name="secondaryButton"):
        button = QPushButton(text)
        button.setObjectName(name)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    def _build_ui(self):
        root = QWidget()
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        sidebar = card("sidebar")
        self.sidebar = sidebar
        sidebar.setFixedWidth(174)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(22, 30, 20, 24)
        logo = label("F", "logo")
        logo.setFixedSize(44, 44)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addWidget(logo)
        nav.addSpacing(8)
        nav.addWidget(label("FlowGuard", "brand"))
        nav.addWidget(label("把注意力，留给重要的事。", "muted", wrap=True))
        nav.addSpacing(32)
        nav.addWidget(label("你的工作台", "navActive"))
        nav.addWidget(label("任务 → 绕路 → 归航", "small", wrap=True))
        nav.addStretch()
        nav.addWidget(label("由你掌握节奏", "sectionLabel"))
        nav.addWidget(label("允许必要的探索，也给回来留条线索。", "muted", wrap=True))
        nav.addSpacing(18)
        self.settings_button = self._button("模型连接", self.open_settings)
        nav.addWidget(self.settings_button)
        nav.addWidget(label("Windows · 本地轨迹", "small", wrap=True))
        outer.addWidget(sidebar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        body = QVBoxLayout(content)
        body.setContentsMargins(30, 26, 30, 24)
        body.setSpacing(18)
        heading = QHBoxLayout()
        titles = QVBoxLayout()
        titles.addWidget(label("FOCUS WITH INTENTION", "eyebrow"))
        titles.addWidget(label("每次回来，都接得上。", "title"))
        titles.addWidget(label("理解必要的绕路，记住下一步。", "muted"))
        heading.addLayout(titles, 1)
        self.theme_button = self._button("", self._toggle_theme, "textButton")
        heading.addWidget(self.theme_button, 0, Qt.AlignmentFlag.AlignTop)
        self.session_badge = label("未开始", "badge")
        heading.addWidget(self.session_badge, 0, Qt.AlignmentFlag.AlignTop)
        body.addLayout(heading)
        task = card()
        box = QVBoxLayout(task)
        box.setContentsMargins(20, 18, 20, 18)
        row = QHBoxLayout()
        row.addWidget(label("01   现在，想完成什么？", "sectionLabel"))
        row.addStretch()
        self.mode = QComboBox()
        self.mode.setAccessibleName("护航模式")
        self.mode.addItem("交互演示 · 不采集屏幕", "demo")
        self.mode.addItem("实时 AI · Windows", "live")
        self.mode.currentIndexChanged.connect(self._mode_changed)
        row.addWidget(self.mode)
        box.addLayout(row)
        row = QHBoxLayout()
        self.task_input = QLineEdit()
        self.task_input.setMaxLength(500)
        self.task_input.setAccessibleName("当前任务")
        self.task_input.setPlaceholderText("例如：完成调度实验，并验证测试结果")
        self.task_input.returnPressed.connect(self.toggle_session)
        row.addWidget(self.task_input, 1)
        self.start_button = self._button(
            "开始护航", self.toggle_session, "primaryButton"
        )
        self.start_button.setToolTip("Ctrl+Enter 开始 / 暂停 / 继续")
        row.addWidget(self.start_button)
        self.end_button = self._button("结束", self.end_session)
        row.addWidget(self.end_button)
        box.addLayout(row)
        self.mode_note = label("", "small", wrap=True)
        box.addWidget(self.mode_note)
        self.demo_panel = QWidget()
        row = QHBoxLayout(self.demo_panel)
        row.setContentsMargins(0, 4, 0, 0)
        self.sample_button = self._button(
            "填入示例任务", self.use_example, "textButton"
        )
        self.demo_button = self._button("下一步：编辑代码", self.advance_demo, "primaryButton")
        row.addWidget(self.sample_button)
        row.addStretch()
        row.addWidget(label("编辑 → 查资料 → 娱乐 → 返回", "small"))
        row.addWidget(self.demo_button)
        box.addWidget(self.demo_panel)
        body.addWidget(task)
        self.notice = label("", "notice", wrap=True)
        self.notice.hide()
        self.task_input.textChanged.connect(self._task_text_changed)
        body.addWidget(self.notice)
        row = QHBoxLayout()
        self.elapsed_value = label("00:00", "metricValue")
        self.event_value = label("0", "metricValue")
        self.detour_value = label("0", "metricValue")
        self.error_value = label("0", "metricValue")
        for title, value in [
            ("本次护航", self.elapsed_value),
            ("轨迹事件", self.event_value),
            ("必要绕路", self.detour_value),
            ("分析失败", self.error_value),
        ]:
            tile = card("metric")
            layout = QHBoxLayout(tile)
            layout.setContentsMargins(16, 12, 16, 12)
            layout.addWidget(label(title, "small"))
            layout.addStretch()
            layout.addWidget(value)
            row.addWidget(tile)
        body.addLayout(row)
        self.main_row = QGridLayout()
        self.main_row.setSpacing(18)
        state = card()
        box = QVBoxLayout(state)
        box.setContentsMargins(22, 20, 22, 20)
        box.addWidget(label("02   此刻的方向", "sectionLabel"))
        row = QHBoxLayout()
        self.orbit = Orbit()
        row.addWidget(self.orbit)
        text = QVBoxLayout()
        self.state_value = label("等待出发", "stateValue")
        self.state_hint = label("先给这段时间一个目标", "muted", wrap=True)
        self.confidence_value = label("尚无判断", "small", wrap=True)
        for widget in [self.state_value, self.state_hint, self.confidence_value]:
            text.addWidget(widget)
        row.addLayout(text, 1)
        box.addLayout(row)
        self.context_value = label(
            "开始后，这里会显示当前工作位置。", "context", wrap=True
        )
        self.reason_value = label(
            "同一个应用，也可能承载不同意图。", "muted", wrap=True
        )
        box.addWidget(self.context_value)
        box.addWidget(self.reason_value)
        box.addStretch()
        self.retry_button = self._button(
            "重试当前窗口", self.retry_analysis, "textButton"
        )
        self.retry_button.hide()
        box.addWidget(self.retry_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.state_card = state
        self.main_row.addWidget(state, 0, 0)
        anchor = card("anchorCard")
        box = QVBoxLayout(anchor)
        box.setContentsMargins(22, 20, 22, 20)
        box.setSpacing(9)
        box.addWidget(label("03   留一条回来的线索", "sectionLabel"))
        box.addWidget(label("Resume Anchor", "anchorTitle"))
        self.anchor_position = label("还没有工作轨迹", "anchorValue", wrap=True)
        self.anchor_problem = label("证据不足时，会明确告诉你。", "muted", wrap=True)
        self.anchor_next = label("写下目标，开始第一步。", "anchorNext", wrap=True)
        for title, value in [
            ("上次做到", self.anchor_position),
            ("已知线索", self.anchor_problem),
            ("建议下一步", self.anchor_next),
        ]:
            box.addWidget(label(title, "small"))
            box.addWidget(value)
        box.addStretch()
        self.copy_button = self._button("复制恢复线索", self.copy_anchor, "textButton")
        box.addWidget(self.copy_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.anchor_card = anchor
        self.main_row.addWidget(anchor, 0, 1)
        self.main_row.setColumnStretch(0, 1)
        self.main_row.setColumnStretch(1, 1)
        body.addLayout(self.main_row)
        trail = card()
        box = QVBoxLayout(trail)
        box.setContentsMargins(20, 16, 20, 12)
        row = QHBoxLayout()
        row.addWidget(label("你的任务轨迹", "sectionLabel"))
        row.addStretch()
        self.correct_button = self._button(
            "更正选中判断", self.correct_selected, "textButton"
        )
        self.export_button = self._button(
            "导出本次记录 ↗", self.export_session, "textButton"
        )
        row.addWidget(self.correct_button)
        row.addWidget(self.export_button)
        box.addLayout(row)
        self.timeline = QListWidget()
        self.timeline.setAccessibleName("任务轨迹")
        self.timeline.setMinimumHeight(155)
        self.timeline.setMaximumHeight(240)
        self.timeline.itemSelectionChanged.connect(self._sync_controls)
        box.addWidget(self.timeline)
        self.empty_hint = label(
            "还没有记录。每次稳定的上下文变化，都会在这里留下一条线索。",
            "muted",
            wrap=True,
        )
        box.addWidget(self.empty_hint)
        box.addWidget(
            label(
                "最近 50 条 · 导出保留全部事件与更正记录 · 事件数不代表专注时长",
                "small",
                wrap=True,
            )
        )
        body.addWidget(trail)
        self.privacy = label("", "footer", wrap=True)
        body.addWidget(self.privacy)
        body.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        self.setCentralWidget(root)
