"""Per-launch model configuration; credentials remain in memory."""

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QCheckBox,
    QDialogButtonBox,
)
from app.config.api_config import APISettings, LLMProvider
from .widgets import PopupComboBox, label


class SettingsDialog(QDialog):
    def __init__(self, settings=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("模型连接 · FlowGuard")
        self.setMinimumWidth(540)
        self.settings = None
        layout = QVBoxLayout(self)
        layout.addWidget(label("连接你的视觉模型", "dialogTitle"))
        layout.addWidget(
            label(
                "密钥仅用于本次运行，不会写入会话或导出文件。也可通过 .env 配置。",
                wrap=True,
            )
        )
        form = QFormLayout()
        self.provider = PopupComboBox()
        self.provider.addItems(["openai", "gemini"])
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setAccessibleName("API Key")
        self.model = QLineEdit("gpt-4o-mini")
        self.endpoint = QLineEdit("https://api.openai.com/v1")
        form.addRow("服务商", self.provider)
        form.addRow("API Key", self.key)
        form.addRow("模型", self.model)
        form.addRow("API 地址", self.endpoint)
        layout.addLayout(form)
        self.provider.currentTextChanged.connect(self._provider_changed)
        if settings:
            self.provider.setCurrentText(settings.provider.value)
            self.key.setText(settings.api_key)
            self.model.setText(settings.model)
            self.endpoint.setText(settings.base_url)
            self.endpoint.setEnabled(settings.provider is LLMProvider.OPENAI)
        self.consent = QCheckBox(
            "我了解：实时模式会将主屏截图、任务与窗口标题发送至上述服务商。"
        )
        layout.addWidget(self.consent)
        layout.addWidget(
            label(
                "截图只在内存处理；本机会保存任务、窗口标题和文字轨迹。暂停即停止新采集；已发出的请求无法撤回。",
                wrap=True,
            )
        )
        self.error = label("", "error", wrap=True)
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("应用连接")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _provider_changed(self, provider):
        self.key.clear()
        self.model.setText(
            "gpt-4o-mini" if provider == "openai" else "gemini-3.5-flash-lite"
        )
        self.endpoint.setText(
            "https://api.openai.com/v1"
            if provider == "openai"
            else "https://generativelanguage.googleapis.com"
        )
        self.endpoint.setEnabled(provider == "openai")

    def _save(self):
        try:
            if not self.consent.isChecked():
                raise ValueError("请先阅读并确认截图发送说明。")
            if not self.key.text().strip():
                raise ValueError("请填写 API Key。")
            self.settings = APISettings(
                LLMProvider(self.provider.currentText()),
                self.key.text().strip(),
                self.model.text().strip(),
                self.endpoint.text().strip().rstrip("/"),
            )
        except ValueError as exc:
            self.error.setText(str(exc))
            return
        self.accept()
