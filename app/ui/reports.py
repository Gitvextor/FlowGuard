"""Session statistics and local history views for the desktop workbench."""

from collections import Counter
from PyQt6.QtCore import Qt, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QGridLayout, QHBoxLayout, QProgressBar, QListWidget, QListWidgetItem,
    QScrollArea, QVBoxLayout, QWidget,
)

from app.core.models import ActivityState
from .widgets import PopupComboBox, STATE_STYLE, card, farm_art, label


CHART_COLORS = {
    ActivityState.MAIN_TASK: "#85A898",
    ActivityState.NECESSARY_DETOUR: "#C2A370",
    ActivityState.DISTRACTION: "#CB9586",
}


class ReportPage(QScrollArea):
    def __init__(self, title):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        sheet = QWidget()
        sheet.setObjectName("farmDesk")
        self.body = QVBoxLayout(sheet)
        self.body.setContentsMargins(24, 22, 24, 24)
        self.body.setSpacing(16)
        self.body.addWidget(label(title, "title"))
        self.setWidget(sheet)


class StatisticsPage(ReportPage):
    def __init__(self):
        super().__init__("护航统计")
        self.task = label("还没有护航记录", "muted", wrap=True)
        self.body.addWidget(self.task)
        row = QHBoxLayout()
        self.values = []
        for name, art in [("护航时长", "watch"), ("轨迹事件", "steps"), ("偏离记录", "turn")]:
            tile = card("metric")
            inner = QHBoxLayout(tile)
            icon = label()
            icon.setPixmap(farm_art(art))
            inner.addWidget(icon)
            stack = QVBoxLayout()
            stack.addWidget(label(name, "small"))
            value = label("0", "metricValue")
            self.values.append(value)
            stack.addWidget(value)
            inner.addLayout(stack, 1)
            row.addWidget(tile, 1)
        self.body.addLayout(row)
        panel = card()
        box = QVBoxLayout(panel)
        box.setContentsMargins(20, 16, 20, 18)
        box.addWidget(label("本次活动分布", "sectionLabel"))
        grid = QGridLayout()
        self.rows = {}
        for i, (state, color) in enumerate(CHART_COLORS.items()):
            name = STATE_STYLE[state][0]
            grid.addWidget(label(name), i, 0)
            bar = QProgressBar()
            bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; border-radius: 4px; }}")
            bar.setRange(0, 100)
            bar.setTextVisible(False)
            bar.setFixedHeight(10)
            grid.addWidget(bar, i, 1)
            count = label()
            count.setMinimumWidth(95)
            count.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            grid.addWidget(count, i, 2)
            self.rows[state] = bar, count
        grid.setColumnStretch(1, 1)
        grid.setVerticalSpacing(16)
        box.addLayout(grid)
        self.note = label("", "small", wrap=True)
        box.addWidget(self.note)
        self.body.addWidget(panel)
        self.body.addStretch()

    def update_counts(self, task, elapsed, events, drift, failures):
        self.task.setText(task or "还没有护航记录")
        for widget, value in zip(self.values, [elapsed, len(events), drift]):
            widget.setText(str(value))
        counts = Counter(event.state for event in events)
        for state, (bar, value) in self.rows.items():
            n = counts[state]
            percent = round(100*n/len(events)) if events else 0
            bar.setValue(percent)
            value.setText(f"{n} 次 · {percent}%")
        self.note.setText(f"按轨迹事件计数   ·   分析失败 {failures} 次" if events or failures else "第一条轨迹生成后，这里会显示各类活动的占比。")


class EventStrip(QWidget):
    selected = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.records = []
        self.active = -1
        self.setFixedHeight(30)
        self.setAccessibleName("事件顺序，从最早到最近")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event):
        if not self.records:
            return
        painter = QPainter(self)
        step = self.width() / len(self.records)
        for i, record in enumerate(self.records):
            painter.fillRect(QRectF(i*step, 5, max(1, step-min(2, step/8)), 17),
                             QColor(CHART_COLORS[record.state]))
        if 0 <= self.active < len(self.records):
            painter.setPen(QPen(QColor("#523A30"), 2))
            painter.drawRect(QRectF(self.active*step+1, 2, max(1, step-2), 23))

    def mousePressEvent(self, event):
        if self.records and event.button() == Qt.MouseButton.LeftButton:
            i = int(event.position().x()*len(self.records)/max(1,self.width()))
            self.selected.emit(min(len(self.records)-1,max(0,i)))


class HistoryPage(ReportPage):
    def __init__(self, store):
        super().__init__("历史轨迹")
        self.store = store
        self.selector = PopupComboBox()
        self.selector.setAccessibleName("选择护航会话")
        self.body.addWidget(label("护航会话", "sectionLabel"))
        self.body.addWidget(self.selector)
        panel = card()
        box = QVBoxLayout(panel)
        box.setContentsMargins(16, 14, 16, 14)
        self.heading = label("", "sectionLabel", wrap=True)
        box.addWidget(self.heading)
        self.overview = label("事件顺序（早 → 晚）   ·   绿：主任务   金：绕路   红：偏航", "small", wrap=True)
        box.addWidget(self.overview)
        self.strip = EventStrip()
        box.addWidget(self.strip)
        self.strip.selected.connect(lambda i: self.events.setCurrentRow(self.events.count()-1-i))
        self.events = QListWidget()
        self.events.setAccessibleName("历史会话事件")
        self.events.setWordWrap(True)
        box.addWidget(self.events)
        self.detail = label("", "muted", wrap=True)
        box.addWidget(self.detail)
        self.body.addWidget(panel, 1)
        self.selector.currentIndexChanged.connect(self.load_selected)
        self.events.currentItemChanged.connect(self.show_detail)

    def refresh(self):
        selected = self.selector.currentData()
        self.selector.blockSignals(True)
        self.selector.clear()
        for key, task, stamp in self.store.list_sessions():
            self.selector.addItem(f"{stamp[:16].replace('T',' ')}   ·   {task}", key)
        index = self.selector.findData(selected) if selected else -1
        if index >= 0:
            self.selector.setCurrentIndex(index)
        self.selector.blockSignals(False)
        self.selector.setEnabled(self.selector.count() > 0)
        self.load_selected()

    def load_selected(self):
        key = self.selector.currentData()
        current = self.events.currentItem()
        keep = current.data(Qt.ItemDataRole.UserRole + 1) if current and key == getattr(self, "_shown_key", None) else None
        self._shown_key = key
        self.events.clear()
        self.detail.clear()
        self.strip.records = []
        self.strip.hide()
        self.overview.hide()
        if not key:
            self.heading.setText("还没有保存的会话")
            return
        try:
            events = self.store.get_events(key)
        except (OSError, ValueError) as exc:
            self.heading.setText(f"读取记录失败：{exc}")
            return
        self.heading.setText(f"会话时间线   ·   {len(events)} 条事件" if events else "本次会话还没有轨迹事件")
        self.strip.records = events
        self.strip.setVisible(bool(events))
        self.overview.setVisible(bool(events))
        selected_row = 0
        for row, event in enumerate(reversed(events)):
            name = STATE_STYLE[event.state][0]
            item = QListWidgetItem(f"{event.timestamp:%H:%M:%S}    ●    {name}     {event.app_name} · {event.window_title}")
            item.setData(Qt.ItemDataRole.UserRole, event.judgment_details)
            index = len(events) - row - 1
            item.setData(Qt.ItemDataRole.UserRole + 1, index)
            if index == keep:
                selected_row = row
            self.events.addItem(item)
        if events:
            self.events.setCurrentRow(selected_row)

    def show_detail(self, item, previous):
        self.strip.active = item.data(Qt.ItemDataRole.UserRole + 1) if item else -1
        self.strip.update()
        self.detail.setText(item.data(Qt.ItemDataRole.UserRole) if item else "")
