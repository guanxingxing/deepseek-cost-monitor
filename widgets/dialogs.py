import json
import logging

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QSlider,
    QCheckBox,
)

from .styles import CONFIG_DIALOG_QSS

logger = logging.getLogger(__name__)


class ConfigDialog(QDialog):
    """Unified settings dialog used for both first-run setup and ongoing config."""

    def __init__(self, storage, api_keys, daily_budget, opacity, notify_enabled=True, first_run=False, parent=None):
        super().__init__(parent)
        self._storage = storage
        self._first_run = first_run
        self._saved = False

        self._api_keys = list(api_keys) if api_keys else []
        self._daily_budget = daily_budget
        self._opacity = opacity
        self._notify_enabled = notify_enabled

        self.setWindowTitle("DeepSeek Cost Monitor - 首次配置" if first_run else "设置")
        height = 320 if first_run else 430
        self.setFixedSize(460, height)
        self.setStyleSheet(CONFIG_DIALOG_QSS)
        self._build_ui()
        self.show()

    # ------------------------------------------------------------------
    # Public results
    # ------------------------------------------------------------------
    @property
    def saved(self):
        return self._saved

    @property
    def result_api_keys(self):
        return self._api_keys

    @property
    def result_daily_budget(self):
        return self._daily_budget

    @property
    def result_opacity(self):
        return self._opacity

    @property
    def result_notify_enabled(self):
        return self._notify_enabled

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(12)

        lay.addWidget(QLabel("DeepSeek API Key (一行一个，可填多个)"))
        if self._first_run:
            lay.addWidget(QLabel("获取: platform.deepseek.com → API Keys → 创建"))

        self._key_input = QTextEdit()
        self._key_input.setPlaceholderText("sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
        self._key_input.setPlainText("\n".join(self._api_keys))
        self._key_input.setFixedHeight(70)
        lay.addWidget(self._key_input)

        br = QHBoxLayout()
        br.addWidget(QLabel("日预算 (¥)"))
        self._budget_input = QLineEdit(str(self._daily_budget))
        self._budget_input.setFixedWidth(100)
        br.addWidget(self._budget_input)
        br.addStretch()
        lay.addLayout(br)

        if not self._first_run:
            lay.addWidget(QLabel("窗口透明度"))
            self._opacity_slider = QSlider(Qt.Orientation.Horizontal)
            self._opacity_slider.setRange(20, 100)
            self._opacity_slider.setValue(int(self._opacity * 100))
            self._opacity_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
            self._opacity_slider.setTickInterval(10)
            self._op_label = QLabel(f"{self._opacity_slider.value()}%")
            op_row = QHBoxLayout()
            op_row.addWidget(self._opacity_slider)
            op_row.addWidget(self._op_label)
            lay.addLayout(op_row)
            self._opacity_slider.valueChanged.connect(
                lambda v: self._op_label.setText(f"{v}%")
            )

            self._notify_checkbox = QCheckBox("超预算时弹出通知")
            self._notify_checkbox.setChecked(self._notify_enabled)
            lay.addWidget(self._notify_checkbox)

        lay.addStretch()
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        label = "保存并启动" if self._first_run else "保存"
        self._save_btn = QPushButton(label)
        btn_row.addWidget(self._save_btn)
        lay.addLayout(btn_row)

        self._save_btn.clicked.connect(self._on_save)

    # ------------------------------------------------------------------
    # Save logic
    # ------------------------------------------------------------------
    def _on_save(self):
        raw = self._key_input.toPlainText().strip()
        keys = [k.strip() for k in raw.split("\n") if k.strip()]
        if not keys:
            logger.warning("ConfigDialog: no keys entered, aborting save")
            return

        self._api_keys = keys
        self._storage.set_setting("api_keys", json.dumps(keys))

        try:
            b = float(self._budget_input.text().strip())
            self._daily_budget = b
            self._storage.set_setting("daily_budget", str(b))
        except ValueError:
            logger.warning("ConfigDialog: invalid budget value, using default")
            self._daily_budget = 10.0

        if not self._first_run:
            self._opacity = self._opacity_slider.value() / 100.0
            self._storage.set_setting("opacity", str(self._opacity))
            self._notify_enabled = self._notify_checkbox.isChecked()
            self._storage.set_setting("notify_enabled", "1" if self._notify_enabled else "0")

        self._saved = True
        self.accept()
