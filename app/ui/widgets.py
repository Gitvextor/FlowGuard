"""Small native drawing primitives for the FlowGuard dashboard."""

from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen, QFont, QPixmap, QIcon
from PyQt6.QtWidgets import QWidget, QLabel, QFrame, QSizePolicy
from app.core.models import ActivityState

from .theme import HEN_COLORS

STATE_STYLE = {
    ActivityState.MAIN_TASK: ("主任务", "#23745B", "直接推进你的目标"),
    ActivityState.NECESSARY_DETOUR: ("必要绕路", "#96702C", "查找资料，也是在前进"),
    ActivityState.DISTRACTION: ("可能偏航", "#B35D49", "准备好时，从这里继续"),
}


def label(text="", name="", *, wrap=False):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(name)
    widget.setWordWrap(wrap)
    if wrap:
        widget.setMinimumWidth(0)
        widget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return widget


def card(name="card"):
    widget = QFrame()
    widget.setObjectName(name)
    widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return widget


def app_icon(warm=False):
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(HEN_COLORS["#23745B"] if warm else "#23745B"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(QRectF(1, 1, 62, 62), 18, 18)
    painter.setPen(
        QPen(QColor(HEN_COLORS["#F4F7EB"] if warm else "#F4F7EB"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    )
    painter.drawLine(20, 44, 20, 20)
    painter.drawLine(20, 20, 44, 20)
    painter.drawLine(20, 32, 36, 32)
    painter.end()
    return QIcon(pixmap)


class Orbit(QWidget):
    def __init__(self):
        super().__init__()
        self.warm = False
        self.state = None
        self.setMinimumSize(140, 140)
        self.setMaximumSize(190, 190)
        self.setAccessibleName("任务状态指示")

    def set_state(self, state):
        self.state = state
        self.setAccessibleDescription(STATE_STYLE[state][0] if state else "等待开始")
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height()) - 18
        box = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        color = STATE_STYLE[self.state][1] if self.state else "#9AA69B"
        track = "#E3E9DF"
        if self.warm:
            color, track = HEN_COLORS[color], HEN_COLORS[track]
        painter.setPen(QPen(QColor(track), 10))
        painter.drawEllipse(box.adjusted(8, 8, -8, -8))
        painter.setPen(
            QPen(QColor(color), 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        )
        painter.drawArc(box.adjusted(8, 8, -8, -8), 45 * 16, 265 * 16)
        painter.setPen(QColor(color))
        font = QFont("Segoe UI", 28)
        font.setWeight(QFont.Weight.Light)
        painter.setFont(font)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, "F")
        painter.end()
