"""Small native drawing primitives for the FlowGuard dashboard."""

from pathlib import Path
from math import sin, tau

from PyQt6.QtCore import QPoint, QPropertyAnimation, QEasingCurve, Qt, QRectF, QTimer, QElapsedTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QFont, QPixmap, QIcon, QRadialGradient
from PyQt6.QtWidgets import QComboBox, QListView, QStyle, QWidget, QLabel, QFrame, QSizePolicy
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


def farm_art(name):
    return QPixmap(str(Path(__file__).with_name("farm_art") / f"{name}.png"))


class Orbit(QWidget):
    interaction_finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.warm = False
        self.state = None
        self.portrait = farm_art("portrait")
        self.medallion = farm_art("medallion")
        self.hen = farm_art("portrait-hen")
        self.heart = farm_art("heart-red")
        self.phase = QElapsedTimer()
        self.reaction = QElapsedTimer()
        self.action = None
        self.frames = QTimer(self)
        self.frames.setInterval(40)
        self.frames.timeout.connect(self._tick)
        self.setFixedSize(165, 165)
        self.setAccessibleName("护航小鸡")

    def set_state(self, state):
        self.state = state
        self.setAccessibleDescription(STATE_STYLE[state][0] if state else "等待开始")
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.phase.start()
        self.frames.start()

    def hideEvent(self, event):
        self.frames.stop()
        if self.action:
            self.action = None
            self.interaction_finished.emit()
        super().hideEvent(event)

    def react(self, action):
        self.action = action
        self.reaction.start()
        self.update()

    def _tick(self):
        if self.action and self.reaction.elapsed() >= 1700:
            self.action = None
            self.interaction_finished.emit()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.medallion if self.warm else self.portrait)
        # Static inset and ground shadow keep the frame anchored as the bird moves.
        inset = QRadialGradient(82, 79, 69)
        inset.setColorAt(0, QColor("#ffe3b2" if self.warm else "#fff1d3"))
        inset.setColorAt(1, QColor("#f3d098" if self.warm else "#f4e2c2"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(inset)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.drawEllipse(QRectF(15, 15, 135, 135))
        painter.setBrush(QColor(102, 67, 36, 50))
        painter.drawEllipse(QRectF(44, 125, 75, 8))
        seconds = self.phase.elapsed()/1000 if self.phase.isValid() else 0
        lift = 3 + 3*sin(tau*seconds/1.8)
        age = self.reaction.elapsed()/1000 if self.action else 0
        angle = 0
        if self.action == "pet":
            lift += 8*abs(sin(tau*age/1.7))
            for x, delay in ((107, 0), (120, .3)):
                progress = (age-delay)/1.2
                if 0 <= progress <= 1:
                    painter.setOpacity(1-progress)
                    painter.drawPixmap(x, round(46-18*progress), 14, 14, self.heart)
            painter.setOpacity(1)
        elif self.action == "feed":
            angle = 18*abs(sin(tau*age/1.1))
            painter.setBrush(QColor("#ae722e"))
            for i in range(3):
                if age < .55*(i+1):
                    painter.drawRect(118+i*3, 122-i%2*3, 3, 2)
        painter.translate(85, 125-round(lift))
        painter.rotate(angle)
        painter.drawPixmap(-55, -91, self.hen)


class PopupComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setView(QListView())
        self._slide = QPropertyAnimation(self)
        self._slide.setPropertyName(b"pos")
        self._slide.setDuration(160)
        self._slide.setEasingCurve(QEasingCurve.Type.OutBack)

    def showPopup(self):
        self._slide.stop()
        super().showPopup()
        popup = self.view().window()
        popup.setFrameShape(QFrame.Shape.NoFrame)
        if self.style().styleHint(QStyle.StyleHint.SH_Widget_Animate, None, self):
            target = popup.pos()
            offset = 5 if target.y() < self.mapToGlobal(QPoint()).y() else -5
            self._slide.setTargetObject(popup)
            self._slide.setStartValue(target + QPoint(0, offset))
            self._slide.setEndValue(target)
            self._slide.start()

    def hidePopup(self):
        self._slide.stop()
        super().hidePopup()
