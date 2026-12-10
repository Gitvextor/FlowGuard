"""Try the real companion in-page and configure future reminders."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QPushButton, QVBoxLayout, QSpinBox, QFormLayout

from .companion import Companion, PET_SIZES, FOLLOWUP_SECONDS, REMINDER_PACES
from .reports import ReportPage
from .widgets import card, label


class ReminderPage(ReportPage):
    size_changed = pyqtSignal(int)
    visibility_changed = pyqtSignal(bool)
    intervals_changed = pyqtSignal(tuple)

    def __init__(self, preferences):
        super().__init__("桌宠与提醒")
        self.preferences = preferences
        panels = QHBoxLayout()
        panels.setSpacing(16)
        stage = card()
        left = QVBoxLayout(stage)
        left.setContentsMargins(20, 18, 20, 18)
        left.addWidget(label("提醒预览", "sectionLabel"))
        self.preview = Companion(None, lambda: True, None, None, preview_parent=stage)
        self.preview.demo = True
        left.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignCenter)
        choices = QHBoxLayout()
        self.samples = []
        for level, name in enumerate(("轻提醒", "再次提醒", "回到任务"), 1):
            button = QPushButton(name)
            button.setObjectName("previewLevel")
            button.setCheckable(True)
            button.clicked.connect(lambda checked, n=level: self.play(n))
            self.samples.append(button)
            choices.addWidget(button)
        left.addLayout(choices)
        left.addStretch()
        self.preview.alert_changed.connect(self.mark_level)
        panels.addWidget(stage, 1)

        settings = card()
        right = QVBoxLayout(settings)
        right.setContentsMargins(20, 18, 20, 18)
        right.setSpacing(12)
        self.visible_check = QCheckBox("护航时显示桌面小鸡")
        self.visible_check.setChecked(preferences.value("pet/visible", True, type=bool))
        right.addWidget(self.visible_check)
        right.addWidget(label("桌宠大小", "sectionLabel"))
        sizes = QHBoxLayout()
        self.size_buttons = {}
        for percent in PET_SIZES:
            button = QPushButton(f"{percent}%")
            button.setCheckable(True)
            button.setObjectName("previewLevel")
            button.clicked.connect(lambda checked, n=percent: self.choose_size(n))
            sizes.addWidget(button)
            self.size_buttons[percent] = button
        right.addLayout(sizes)
        right.addWidget(label("左侧按桌面实际大小预览；右键桌面小鸡也能调整。", "muted", wrap=True))
        saved_size = preferences.value("pet/size", 100, type=int)
        self.apply_size(saved_size if saved_size in PET_SIZES else 100)
        right.addSpacing(8)
        right.addWidget(label("持续偏航时的提醒节奏", "sectionLabel"))
        presets = QHBoxLayout()
        self.presets = {}
        for name, seconds in REMINDER_PACES.items():
            button = QPushButton(name)
            button.setObjectName("previewLevel")
            button.setCheckable(True)
            button.clicked.connect(lambda checked, n=name: self.apply_preset(n))
            presets.addWidget(button)
            self.presets[name] = button
        right.addLayout(presets)

        legacy = REMINDER_PACES.get(preferences.value("pet/pace", "标准"), 10)
        defaults = (legacy, legacy, FOLLOWUP_SECONDS)
        saved = preferences.value("pet/intervals", defaults)
        try:
            values = tuple(map(int, saved))
            if len(values) != 3 or any(not 1 <= n <= 3600 for n in values):
                values = defaults
        except (ValueError, TypeError):
            values = defaults
        fields = QFormLayout()
        fields.setVerticalSpacing(10)
        self.inputs = []
        for title, seconds in zip(("轻提醒后，多久再次提醒", "再次提醒后，多久提示回到任务", "回到任务后，多久扑翅提醒"), values):
            field = QSpinBox()
            field.setRange(1, 3600)
            field.setSuffix(" 秒")
            field.setKeyboardTracking(False)
            field.setAccessibleName(title)
            field.setValue(seconds)
            fields.addRow(label(title), field)
            self.inputs.append(field)
        right.addLayout(fields)
        self.feedback = label("", "small", wrap=True)
        right.addWidget(self.feedback)
        right.addStretch()
        panels.addWidget(settings, 1)
        self.body.addLayout(panels)
        self.body.addStretch()
        self.sync_timing()
        self.visible_check.toggled.connect(self.save_visibility)
        for field in self.inputs:
            field.valueChanged.connect(self.save_intervals)

    def apply_size(self, percent):
        self.percent = percent
        self.preview.set_size(percent)
        for n, button in self.size_buttons.items():
            button.setChecked(n == percent)

    def choose_size(self, percent):
        self.apply_size(percent)
        self.preferences.setValue("pet/size", percent)
        self.size_changed.emit(percent)
        self.feedback.setText(f"桌宠大小已设为 {percent}%")

    @property
    def intervals(self):
        return tuple(field.value() for field in self.inputs)

    def sync_timing(self):
        values = self.intervals
        self.preview.set_intervals(values)
        for name, seconds in REMINDER_PACES.items():
            self.presets[name].setChecked(values == (seconds, seconds, FOLLOWUP_SECONDS))

    def apply_preset(self, name):
        seconds = REMINDER_PACES[name]
        for field, value in zip(self.inputs, (seconds, seconds, FOLLOWUP_SECONDS)):
            field.blockSignals(True)
            field.setValue(value)
            field.blockSignals(False)
        self.save_intervals()
        self.feedback.setText(f"已应用{name}档，可继续调整秒数")

    def save_intervals(self):
        self.sync_timing()
        self.preferences.setValue("pet/intervals", list(self.intervals))
        self.intervals_changed.emit(self.intervals)
        self.feedback.setText("提醒间隔已保存")

    def save_visibility(self, visible):
        self.preferences.setValue("pet/visible", visible)
        self.visibility_changed.emit(visible)
        self.feedback.setText("已开启桌面小鸡" if visible else "已隐藏桌面小鸡")

    def play(self, level):
        self.preview.status("alert", self.samples[level-1].text(), level=level)
        self.preview.clock.start()

    def mark_level(self, level):
        for i, button in enumerate(self.samples, 1):
            button.setChecked(i == level)

    def showEvent(self, event):
        super().showEvent(event)
        self.preview.show()
        self.play(1)

    def hideEvent(self, event):
        self.preview.retire()
        super().hideEvent(event)
