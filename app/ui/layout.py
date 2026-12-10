"""Visual hierarchy of the native FlowGuard workspace."""

from PyQt6.QtCore import Qt, QSize, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QWidget, QProgressBar, QStackedWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLineEdit,
    QListWidget,
    QScrollArea,
    QPushButton,
)
from .reminder_page import ReminderPage
from .reports import HistoryPage, StatisticsPage
from .widgets import PopupComboBox, label, card, Orbit, farm_art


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
        sidebar.setFixedWidth(223)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(15, 20, 15, 16)
        brand = QVBoxLayout()
        brand.setSpacing(2)
        self.brand_logo = logo = label("F", "logo")
        logo.setFixedSize(42, 42)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        names = QVBoxLayout()
        names.addWidget(label("FlowGuard", "brand"), 0, Qt.AlignmentFlag.AlignHCenter)
        names.addWidget(label("任务护航助手", "muted"), 0, Qt.AlignmentFlag.AlignHCenter)
        brand.addLayout(names)
        nav.addLayout(brand)
        nav.addSpacing(26)
        self.page_buttons = []
        for title, art, action in [
            ("任务工作台", "walnut-desk", lambda: self._open_page(0)),
            ("护航统计", "walnut-stats", lambda: self._open_page(1)),
            ("历史轨迹", "walnut-history", lambda: self._open_page(2)),
            ("桌宠与提醒", "walnut-pet", lambda: self._open_page(3)),
        ]:
            button = self._button(title, action, "navButton")
            button.setProperty("currentPage", art == "walnut-desk")
            button.setIcon(QIcon(farm_art(art).scaled(24, 24, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)))
            button.setIconSize(QSize(24, 24))
            self.page_buttons.append(button)
            nav.addWidget(button)
        nav.addStretch()
        nav.addSpacing(18)
        self.settings_button = self._button("模型连接", self.open_settings, "connectionButton")
        nav.addWidget(self.settings_button)
        outer.addWidget(sidebar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        content.setObjectName("farmDesk")
        body = QVBoxLayout(content)
        body.setContentsMargins(22, 18, 22, 16)
        body.setSpacing(16)
        heading = QHBoxLayout()
        titles = QVBoxLayout()
        titles.addWidget(label("任务工作台", "title"))
        titles.addWidget(label("你的多任务专注护航伙伴", "muted"))
        heading.addLayout(titles, 1)
        self.theme_button = self._button("", self._toggle_theme, "themeSwitch")
        heading.addWidget(self.theme_button, 0, Qt.AlignmentFlag.AlignTop)
        self.session_badge = label("未开始", "badge")
        heading.addWidget(self.session_badge, 0, Qt.AlignmentFlag.AlignTop)
        body.addLayout(heading)
        task = card()
        box = QVBoxLayout(task)
        box.setContentsMargins(16, 12, 16, 10)
        row = QHBoxLayout()
        row.addWidget(label("当前目标（本次护航做什么？）", "sectionLabel"))
        row.addStretch()
        self.mode = PopupComboBox()
        self.mode.setAccessibleName("护航模式")
        self.mode.addItem("交互演示 · 不采集屏幕", "demo")
        self.mode.addItem("实时 AI · Windows", "live")
        self.mode.currentIndexChanged.connect(self._mode_changed)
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
        self.start_button.setMinimumWidth(78)
        row.addWidget(self.start_button)
        self.end_button = self._button("结束", self.end_session)
        self.end_button.setMinimumWidth(78)
        row.addWidget(self.end_button)
        self.demo_button = self._button("下一步", self.advance_demo, "primaryButton")
        self.demo_button.setMinimumWidth(175)
        row.addWidget(self.demo_button)
        box.addLayout(row)
        self.mode_note = label("", "small", wrap=True)
        self.mode_note.hide()
        self.demo_panel = QWidget()
        self.demo_panel.setStyleSheet("background: transparent")
        row = QHBoxLayout(self.demo_panel)
        row.setContentsMargins(0, 4, 0, 0)
        self.sample_button = self._button(
            "填入示例任务", self.use_example, "textButton"
        )

        row.addWidget(self.sample_button)
        row.addStretch()
        controls = QHBoxLayout()
        controls.addWidget(self.demo_panel, 1)
        controls.addStretch()
        controls.addWidget(self.mode)
        box.addLayout(controls)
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
        self.detour_value.hide()
        self.error_value.hide()
        self.drift_value = label("0", "metricValue")
        self.focus_value = label("—", "metricValue")
        for title, value, art in [
            ("本次护航", self.elapsed_value, "watch"),
            ("轨迹事件", self.event_value, "steps"),
            ("偏离记录", self.drift_value, "turn"),
            ("任务相关占比", self.focus_value, "heart-tile"),
        ]:
            tile = card("metric")
            tile.setMinimumHeight(65)
            layout = QHBoxLayout(tile)
            layout.setContentsMargins(12, 8, 12, 8)
            icon = label("", "tileIcon")
            icon.setPixmap(farm_art(art))
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon.setFixedSize(38, 38)
            layout.addWidget(icon)
            stack = QVBoxLayout()
            stack.setSpacing(0)
            stack.addWidget(label(title, "small"))
            stack.addWidget(value)
            layout.addLayout(stack, 1)
            row.addWidget(tile, 1)
        self.focus_value.setToolTip("已分类事件中，主任务和必要绕路所占比例")
        body.addLayout(row)
        self.main_row = QGridLayout()
        self.main_row.setSpacing(18)
        state = card()
        box = QVBoxLayout(state)
        box.setContentsMargins(16, 15, 16, 12)
        state.setMinimumHeight(235)
        row = QHBoxLayout()
        self.orbit = Orbit()
        portrait = QVBoxLayout()
        portrait.addWidget(self.orbit, 0, Qt.AlignmentFlag.AlignHCenter)
        gestures = QHBoxLayout()
        gestures.setSpacing(5)
        for title, action in (("摸一摸", "pet"), ("喂一口", "feed")):
            gestures.addWidget(self._button(title, lambda checked=False, a=action: self._pet_gesture(a), "petButton"))
        portrait.addLayout(gestures)
        self.orbit.interaction_finished.connect(self._sync_pet_bubble)
        row.addLayout(portrait)
        text = QVBoxLayout()
        self.bubble = label("准备好了就出发吧！", "petBubble")
        speech = card("speech")
        line = QHBoxLayout(speech)
        line.setContentsMargins(9, 6, 9, 6)
        heart = label()
        heart.setPixmap(farm_art("heart-red").scaledToWidth(17, Qt.TransformationMode.SmoothTransformation))
        line.addWidget(heart)
        line.addWidget(self.bubble)
        text.addWidget(speech, 0, Qt.AlignmentFlag.AlignLeft)
        self.state_value = label("等待出发", "stateValue")
        self.state_hint = label("", "muted", wrap=True)
        self.confidence_value = label("", "small", wrap=True)
        state_heading = QHBoxLayout()
        state_heart = label()
        state_heart.setPixmap(farm_art("heart-red"))
        state_heart.setFixedWidth(26)
        state_heading.setSpacing(6)
        state_heading.addWidget(state_heart)
        state_heading.addWidget(self.state_value, 1)
        text.addLayout(state_heading)
        for widget in [self.state_hint, self.confidence_value]:
            text.addWidget(widget)
        self.stage_bar = QProgressBar()
        self.stage_bar.setTextVisible(False)
        self.stage_bar.setFixedHeight(8)
        self.stage_bar.hide()
        text.addWidget(self.stage_bar)
        row.setSpacing(20)
        row.addLayout(text, 1)
        box.addLayout(row)
        self.context_value = label(
            "", "context", wrap=True
        )
        self.reason_value = label(
            "", "muted", wrap=True
        )
        text.insertWidget(2, self.context_value)
        text.insertWidget(3, self.reason_value)
        box.addStretch()
        self.retry_button = self._button(
            "重试当前窗口", self.retry_analysis, "textButton"
        )
        self.retry_button.hide()
        box.addWidget(self.retry_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.state_card = state
        self.main_row.addWidget(self._section("当前状态 · 护航陪伴", state), 0, 0)
        anchor = card("anchorCard")
        box = QVBoxLayout(anchor)
        box.setContentsMargins(16, 15, 16, 12)
        box.setSpacing(6)
        pin = QHBoxLayout()
        icon = label()
        icon.setPixmap(farm_art("pin"))
        pin.addWidget(icon)
        pin.addWidget(label("接着上次做", "anchorTitle"), 1)
        box.addLayout(pin)
        self.anchor_position = label("还没有工作轨迹", "anchorValue", wrap=True)
        self.anchor_problem = label("证据不足时，会明确告诉你。", "anchorClues", wrap=True)
        self.anchor_next = label("写下目标，开始第一步。", "anchorNext", wrap=True)
        self.anchor_fields = []
        self.anchor_empty = label("有了第一条工作记录，就能从这里接着做。", "muted", wrap=True)
        box.addWidget(self.anchor_empty)
        for title, value in [
            ("上次做到", self.anchor_position),
            ("已知线索", self.anchor_problem),
            ("建议下一步", self.anchor_next),
        ]:
            field = label(title, "small")
            box.addWidget(field)
            box.addWidget(value)
            self.anchor_fields.extend((field, value))
            field.hide()
            value.hide()
        box.addStretch()
        self.copy_button = self._button("复制恢复线索", self.copy_anchor, "textButton")
        box.addWidget(self.copy_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.anchor_card = self._section("记忆锚点 · 接着上次做", anchor)
        self.main_row.addWidget(self.anchor_card, 0, 1)
        self.main_row.setColumnStretch(0, 1)
        self.main_row.setColumnStretch(1, 1)
        body.addLayout(self.main_row)
        trail = card()
        box = QVBoxLayout(trail)
        box.setContentsMargins(1, 1, 1, 10)
        box.setSpacing(0)
        strip = card("trailHeader")
        row = QHBoxLayout(strip)
        row.setContentsMargins(14, 3, 14, 3)
        row.addWidget(label("任务轨迹时间线（实时护航日志）", "sectionLabel"))
        tracks = label()
        tracks.setPixmap(farm_art("trail-dots").scaledToWidth(82, Qt.TransformationMode.FastTransformation))
        row.addWidget(tracks)
        row.addStretch()
        self.correct_button = self._button(
            "更正选中判断", self.correct_selected, "textButton"
        )
        self.export_button = self._button(
            "导出本次记录 ↗", self.export_session, "textButton"
        )
        row.addWidget(self.correct_button)
        row.addWidget(self.export_button)
        box.addWidget(strip)
        self.timeline = QListWidget()
        self.timeline.setAccessibleName("任务轨迹")
        self.timeline.setWordWrap(True)
        self.timeline.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.timeline.setMinimumHeight(130)
        self.timeline.setMaximumHeight(240)
        self.timeline.itemSelectionChanged.connect(self._sync_controls)
        box.addWidget(self.timeline)
        self.empty_hint = label(
            "还没有任务记录。",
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
        self.pages = QStackedWidget()
        self.stats_page = StatisticsPage()
        self.history_page = HistoryPage(self.controller.history_store)
        self.reminder_page = ReminderPage(self.preferences)
        self.reminder_page.visibility_changed.connect(self._set_pet_visibility)
        self.reminder_page.intervals_changed.connect(lambda values: self.pet.set_intervals(values))
        for page in (scroll, self.stats_page, self.history_page, self.reminder_page):
            self.pages.addWidget(page)
        self.page_picker = PopupComboBox()
        self.page_picker.setAccessibleName("页面导航")
        self.page_picker.addItems([button.text() for button in self.page_buttons])
        self.page_picker.currentIndexChanged.connect(self._open_page)
        self.page_picker.hide()
        viewport = QVBoxLayout()
        viewport.setContentsMargins(0, 0, 0, 0)
        viewport.setSpacing(0)
        viewport.addWidget(self.page_picker)
        viewport.addWidget(self.pages, 1)
        outer.addLayout(viewport, 1)
        self.setCentralWidget(root)

    def _open_page(self, index):
        self.pages.setCurrentIndex(index)
        self.page_picker.blockSignals(True)
        self.page_picker.setCurrentIndex(index)
        self.page_picker.blockSignals(False)
        for i, button in enumerate(self.page_buttons):
            button.setProperty("currentPage", i == index)
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()
        if index == 1:
            self._refresh_metrics()
        elif index == 2:
            self.history_page.refresh()

    @staticmethod
    def _section(title, panel):
        section = QWidget()
        section.setObjectName("dashboardSection")
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(label(title, "sectionLabel"))
        layout.addWidget(panel, 1)
        return section

    def _pet_gesture(self, action):
        self.orbit.react(action)
        self.bubble.setText("啾！再摸一下。" if action == "pet" else "啄啄……米粒真香。")

    def _sync_pet_bubble(self):
        if self.orbit.action:
            return
        self.bubble.setText({
            "主任务": "主任务进行中，加油！",
            "必要绕路": "记着回来，我帮你守着。",
            "可能偏航": "回到任务？我陪你。",
        }.get(self.state_value.text(), self.state_value.text() or "准备出发"))

    def _set_pet_visibility(self, visible):
        self.pet.setVisible(visible and self.controller.task is not None)
