"""Floating session companion. All timers and painting stay on the Qt thread."""

from PyQt6.QtCore import QElapsedTimer, QPoint, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPolygon, QRegion, QPen
from PyQt6.QtWidgets import QApplication, QLabel, QPushButton, QWidget, QMenu


# Left-facing buff hen, traced on the pixel grid of the supplied reference.
HEN = (
    "      xxxx", "     xrrrx", "    xrrxx", "   xcwccx",
    "  xcxwwxcx xxxx", "  xcxwwxcxxcwwwx", " xooocwxwxcwwccx",
    "  xxcwwwwcwwwwx", " xccwwwccwwwcwcx", "xccwwwwwcxwcxwcx",
    "xcccwcwwwcxxcwx", "xccwcwcwwwwwwxx", " xxcwwwwwwwwcx",
    "  xxcwcwcwccxx", "   xxxxxxxxxx", "  xoocxcoox",
)
INK = dict(x="#71350e", r="#fc401b", c="#dfa361", w="#ffe3ad", o="#ffca19")


class Bird(QWidget):
    clicked = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFixedSize(90, 80)
        self.pose = "waiting"
        self.frame = 0
        self.flap_frame = -1
        self.origin = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("点母鸡展开操作 · 拖动搬家 · 右键调整大小")

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self.origin = event.globalPosition().toPoint()
        self.start_pos = self.window().pos()

    def mouseMoveEvent(self, event):
        if self.origin is not None:
            delta = event.globalPosition().toPoint() - self.origin
            if delta.manhattanLength() >= QApplication.startDragDistance():
                self.window().move(self.start_pos + delta)
                self.window().fit_screen()

    def mouseReleaseEvent(self, event):
        if self.origin is not None and (event.globalPosition().toPoint() - self.origin).manhattanLength() < QApplication.startDragDistance():
            self.clicked.emit()
        self.origin = None

    def paintEvent(self, event):
        p = QPainter(self)
        scale = 5 if self.flap_frame >= 0 else 4
        scale *= self.width() / (110 if self.flap_frame >= 0 else 90)
        p.scale(scale, scale)
        p.fillRect(4, 19, 13, 1, QColor(57, 40, 37, 65))
        hop = (0, -1, -2, -1)[self.frame % 4] if self.pose == "alert" else 0
        breathe = int(self.frame % 12 < 4)
        for y, row in enumerate(HEN):
            for x, pixel in enumerate(row):
                if pixel == " ":
                    continue
                dy = breathe if y < 15 else 0
                if self.pose == "paused" and y < 15:
                    dy = 2
                if self.pose in ("thinking", "detour") and x < 8 and y < 7:
                    dy += int(self.frame % 8 < 3)
                p.fillRect(x+3, y+2+dy+hop, 1, 1, QColor(INK[pixel]))

        if self.flap_frame >= 0:
            lift = (0, 2, 4, 2)[self.flap_frame % 4]
            for i in range(5):
                y = 12 - i * lift // 4
                p.fillRect(10+i, y, 1, 3, QColor("#71350e"))
                p.fillRect(10+i, y, 1, 2, QColor("#ffe3ad"))


# Pixel glyphs avoid font fallback in the emote and action bubbles.
GLYPHS = {
    "heart": ("0110110","1111111","1111111","0111110","0011100","0001000"),
    "signpost": ("00010000","01111100","01111110","01111100","00010000","01111100","11111100","01111100","00010000"),
    "offline": ("0101000","0101000","1111100","1111100","0111000","0010000","0010011","0011110"),
    "alert": ("0110","0110","0110","0110","0000","0110"),
    "triple_alert": ("11011011",)*4 + ("00000000","11011011"),
    "double_alert": ("11011","11011","11011","11011","00000","11011"),
    "wait": ("0000000","0000000","1101101","1101101"),
    "pause": ("11011",)*5,
    "play": ("10000","11100","11111","11100","10000"),
    "stop": ("11111",)*5,
    "desk": ("1111111","1000001","1000001","1111111","0001000","0011100"),
    "ok": ("0000001","0000011","1000110","1101100","0111000"),
}


def draw_token(widget, symbol, ink, tail=False):
    p = QPainter(widget)
    p.setPen(Qt.PenStyle.NoPen)
    unit = widget.width() / 16
    p.scale(unit, unit)
    for y in range(19 if tail else 16):
        for x in range(16):
            radius = (x-7.5)**2 + (y-7.5)**2
            color = None
            if radius <= 60:
                color = "#61483e" if radius > 46 else "#ddc7a6" if radius > 35 and y > 8 else "#fff7e6"
            if tail and y >= 14 and abs(x-7.5) < (19-y)*0.55:
                color = "#674d40" if abs(x-7.5)+1 >= (19-y)*0.55 or y==18 else "#fff7e6"
            if color:
                p.fillRect(x, y, 1, 1, QColor(color))
    rows = GLYPHS[symbol]
    for j, row in enumerate(rows):
        for i, bit in enumerate(row):
            if bit == "1":
                color = "#ff9d74" if symbol=="heart" and j==1 and i==5 else ink
                p.fillRect((16-len(row))//2+i,(16-len(rows))//2+j,1,1,QColor(color))


class Cloud(QLabel):
    short_label = "等待窗口"
    level = 0
    symbol = "heart"
    ink = "#dd5261"

    def paintEvent(self, event):
        painter = QPainter(self)
        zoom = self.parentWidget().zoom
        painter.scale(zoom, zoom)
        w = round(self.width()/zoom)
        h = round(self.height()/zoom) - 12
        points = [(10,2),(w-10,2),(w-10,5),(w-5,5),(w-5,10),(w-2,10),
                  (w-2,h-8),(w-6,h-8),(w-6,h-3),(w-11,h-3),(w-11,h),
                  (w//2+8,h),(w//2-3,h+9),(w//2-3,h),(10,h),(10,h-3),
                  (5,h-3),(5,h-8),(2,h-8),(2,10),(5,10),(5,5),(10,5)]
        painter.setBrush(QColor(("#fff7e6", "#ffecc5", "#ffd49e", "#922e27")[self.level]))
        painter.setPen(QPen(QColor("#61483e"), 3))
        painter.drawPolygon(QPolygon([QPoint(x,y) for x,y in points]))
        scale = (3, 4, 5, 6)[self.level]
        rows = GLYPHS[self.symbol]
        top = (h - len(rows)*scale)//2
        for y,row in enumerate(rows):
            for x,pixel in enumerate(row):
                if pixel == "1":
                    painter.fillRect(13+x*scale, top+y*scale, scale, scale, QColor(self.ink))
        left = 20 + len(rows[0])*scale
        font = self.font()
        font.setPixelSize(20 if len(self.short_label) > 6 else (16, 21, 25, 31)[self.level])
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(self.ink if self.level else "#523a30"))
        painter.drawText(left, 0, w-left-9, h, Qt.AlignmentFlag.AlignCenter, self.short_label)


class ActionBubble(QPushButton):
    def paintEvent(self, event):
        symbol = {"工作台":"desk","暂停":"pause","继续":"play","结束任务":"stop","知道了":"ok"}[self.text()]
        ink = "#bd544a" if symbol=="stop" else "#315e51"
        draw_token(self, symbol, "#98652e" if self.underMouse() else ink)


# Seconds between consecutive alerts while the distracting window stays active.
REMINDER_PACES = {"温和": 30, "标准": 10, "紧凑": 5}
FOLLOWUP_SECONDS = 15
PET_SIZES = (75, 100, 125, 150)


class Companion(QWidget):
    alert_changed = pyqtSignal(int)
    size_requested = pyqtSignal(int)

    def __init__(self, open_dashboard, still_current, pause_resume, end_session, *, preview_parent=None):
        self.embedded = preview_parent is not None
        flags = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        super().__init__(preview_parent, Qt.WindowType.Widget if self.embedded else flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, self.embedded)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("FlowGuard · 农场母鸡")
        self.zoom = 1.0
        self.setFixedSize(268, 165)
        self.still_current = still_current
        self.bird = Bird()
        self.bird.setParent(self)
        self.bird.move(90, 78)
        self.bird.clicked.connect(self.toggle_menu)
        self.caption = Cloud(self)
        self.caption.setGeometry(71, 7, 64, 76)
        self.caption.setContentsMargins(19, 7, 17, 20)
        self.caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption.setStyleSheet("background:transparent;color:#513c37;font:bold 12px 'Microsoft YaHei UI'")
        self.caption.setTextFormat(Qt.TextFormat.PlainText)
        self.caption.setWordWrap(True)
        def button(text, x, y, callback):
            b = ActionBubble(text, self)
            b.setAccessibleName(text)
            b.setToolTip(text)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setGeometry(x, y, 32, 32)
            b.setStyleSheet("QPushButton{background:#fff4d8;color:#5d4037;border:2px solid #956e58;border-radius:14px;font:bold 12px 'Microsoft YaHei UI'} QPushButton:hover{background:#ffe4a7}")
            if callback is not None:
                b.clicked.connect(callback)
            return b
        self.dashboard = button("工作台", 60, 80, open_dashboard)
        self.pause = button("暂停", 169, 75, pause_resume)
        self.finish = button("结束任务", 179, 119, end_session)
        self.menu = False
        self.quiet = QTimer(self)
        self.quiet.setSingleShot(True)
        self.quiet.timeout.connect(self.hide_caption)
        self.dismiss = button("知道了", 58, 124, lambda: self.status("waiting", "提醒已收起", caption="本轮已收起"))
        self.dismiss.setToolTip("知道了，收起本轮提醒，继续护航")
        self.dismiss.setAccessibleName(self.dismiss.toolTip())
        self.clock = QTimer(self)
        self.clock.setInterval(180)
        self.clock.timeout.connect(self.animate)
        self.warning = QTimer(self)
        self.level = 0
        self.set_intervals((10, 10, FOLLOWUP_SECONDS))
        self.warning.setTimerType(Qt.TimerType.PreciseTimer)
        self.warning.timeout.connect(self.escalate)
        self.demo = False
        self.placed = False
        self.hold = QElapsedTimer()
        self.followup = QTimer(self)
        self.followup.setInterval(500)
        self.followup.timeout.connect(self.check_followup)
        self.task_text = ""

    def set_size(self, percent):
        self.zoom = percent / 100
        self.setFixedSize(round(268*self.zoom), round(165*self.zoom))
        for button, x, y in ((self.dashboard,60,80), (self.pause,169,75),
                             (self.finish,179,119), (self.dismiss,58,124)):
            self._place(button, x, y, 32, 32)
        self._place_bird()
        self._place_caption()
        self.refresh_mask()
        self.fit_screen()
        self.update()

    def _place(self, widget, x, y, width, height):
        w, h = round(width*self.zoom), round(height*self.zoom)
        widget.setFixedSize(w, h)
        widget.move(round(x*self.zoom), round(y*self.zoom))

    def _place_bird(self):
        bounds = (80, 65, 110, 100) if self.bird.flap_frame >= 0 else (90, 78, 90, 80)
        self._place(self.bird, *bounds)

    def _place_caption(self):
        width, height = ((134,57), (164,64), (198,70), (246,76))[self.level]
        self._place(self.caption, 126-width//2, max(0,75-height), width, height)

    def contextMenuEvent(self, event):
        if self.embedded:
            return
        menu = QMenu(self)
        menu.addSection("桌宠大小")
        for percent in PET_SIZES:
            action = menu.addAction(f"{percent}%")
            action.setCheckable(True)
            action.setChecked(round(self.zoom*100) == percent)
            action.triggered.connect(lambda checked, n=percent: self.size_requested.emit(n))
        menu.exec(event.globalPos())
        menu.deleteLater()

    def set_intervals(self, values):
        self.intervals = values
        delay = values[1 if self.level == 2 else 0] * 1000
        if self.warning.interval() != delay:
            self.warning.setInterval(delay)

    def hide_caption(self):
        if not self.menu:
            self.caption.hide()
            self.refresh_mask()

    def toggle_menu(self):
        self.menu = not self.menu
        if self.menu:
            self.caption.show()
        elif not self.level:
            self.quiet.start(3000)
        self.refresh_mask()

    def refresh_mask(self):
        for b in (self.dashboard, self.pause, self.finish):
            b.setVisible(self.menu)
        region = QRegion(self.bird.geometry())
        for item in (self.caption,self.dashboard,self.pause,self.finish,self.dismiss):
            if not item.isHidden():
                region |= QRegion(item.geometry())
        self.setMask(region)

    def animate(self):
        if self.bird.flap_frame >= 0:
            self.bird.flap_frame += 1
            if self.bird.flap_frame >= 8:
                self.reset_bird()
                self.refresh_mask()
        self.bird.frame += 1
        self.bird.update()

    def reset_bird(self):
        self.bird.flap_frame = -1
        self._place_bird()

    def check_followup(self):
        if not self.still_current():
            self.hold.invalidate()
            return
        if not self.hold.isValid():
            self.hold.start()
        if self.hold.elapsed() < 1000 * self.intervals[2]:
            return
        self.followup.stop()
        prompt = "回去继续写报告？" if "报告" in self.task_text else "回去继续任务？"
        self.caption.short_label = prompt
        self.caption.setText(prompt)
        self.caption.setToolTip(prompt)
        self.caption.setAccessibleName(prompt)
        self.caption.update()
        self.bird.flap_frame = 0
        self._place_bird()
        self.bird.update()
        self.refresh_mask()

    def fit_screen(self):
        if self.embedded:
            return
        r = QApplication.primaryScreen().availableGeometry()
        self.move(max(r.left(), min(self.x(), r.right()-self.width()+1)),
                  max(r.top(), min(self.y(), r.bottom()-self.height()+1)))

    def status(self, pose, message, *, level=0, caption=None):
        self.followup.stop()
        self.reset_bird()
        self.warning.stop()
        self.level = level
        self.alert_changed.emit(level)
        self.bird.pose = pose
        self.caption.setText(("演示" if self.demo else "实时") + " · " + message)
        self.caption.symbol = {"detour":"signpost", "alert":"alert", "error":"offline", "paused":"pause",
                               "thinking":"wait","waiting":"wait"}.get(pose,"heart")
        if level >= 2:
            self.caption.symbol = "triple_alert" if level == 3 else "double_alert"
        self.caption.ink = "#fff6df" if level == 3 else "#637584" if pose == "error" else "#b43b33" if pose == "alert" else "#d95360" if self.caption.symbol == "heart" else "#997543"
        self.caption.setToolTip(self.caption.text())
        self.caption.setAccessibleName(self.caption.text())
        labels = {"detour":"必要绕路", "return":"主任务", "paused":"已暂停",
                  "waiting":"等待窗口", "thinking":"正在分析", "error":"分析失败"}
        self.caption.short_label = caption or (("可能偏航","仍在偏航","回到任务")[level-1]
                                               if level else labels.get(pose,"护航中"))
        self.caption.level = level
        self._place_caption()
        self.caption.update()
        self.dismiss.setVisible(level > 0)
        self.pause.setText("继续" if pose == "paused" else "暂停")
        self.pause.setToolTip(self.pause.text())
        self.pause.setAccessibleName(self.pause.text())
        self.caption.show()
        self.quiet.stop()
        if not level and pose not in ("error", "paused"):
            self.quiet.start(4200)
        self.refresh_mask()
        self.fit_screen()
        self.bird.update()
        if level in (1, 2):
            self.warning.start(self.intervals[level-1] * 1000)
        elif level == 3:
            self.hold.start()
            self.followup.start()

    def begin(self, demo, task=""):
        self.task_text = task
        self.demo = demo
        self.menu = False
        self.status("waiting", "等待工作窗口")
        if not self.placed:
            r = QApplication.primaryScreen().availableGeometry()
            self.move(r.bottomRight() - QPoint(self.width()+18, self.height()+18))
            self.placed = True
        self.show()
        self.clock.start()

    def retire(self):
        self.followup.stop()
        self.quiet.stop()
        self.warning.stop()
        self.clock.stop()
        self.hide()

    def escalate(self):
        if not self.still_current():
            # The dashboard is excluded from analysis. Returning to the same
            # video may never emit a new snapshot, so keep the timer armed.
            self.caption.hide()
            self.dismiss.hide()
            self.refresh_mask()
            return
        elif self.level == 1:
            self.status("alert", "仍停在刚才的页面。需要接回任务吗？", level=2)
        elif self.level == 2:
            self.status("alert", "还在这个窗口。点我打开工作台，看看上次做到哪了。", level=3)
