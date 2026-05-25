import json
import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from core.balance_api import fetch_first_balance
from core.storage import Storage
from widgets.floating_window import FloatingWindow, W, EXPANDED_H


def get_data_dir():
    if getattr(sys, "frozen", False):
        base = os.path.join(os.environ.get("APPDATA", os.path.dirname(sys.executable)), "DeepSeekCostMonitor")
    else:
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    os.makedirs(base, exist_ok=True)
    return base


def get_keys(storage):
    raw = storage.get_setting("api_keys", "[]")
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("DeepSeek Cost Monitor")
    app.setQuitOnLastWindowClosed(False)

    data_dir = get_data_dir()
    db_path = os.path.join(data_dir, "costs.db")
    storage = Storage(db_path)

    api_keys = get_keys(storage)
    budget_str = storage.get_setting("daily_budget", "10.0")
    try:
        daily_budget = float(budget_str)
    except ValueError:
        daily_budget = 10.0

    if not api_keys:
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout, QTextEdit
        from widgets.styles import CONFIG_DIALOG_QSS

        dialog = QDialog()
        dialog.setWindowTitle("DeepSeek Cost Monitor - 首次配置")
        dialog.setFixedSize(460, 320)
        dialog.setStyleSheet(CONFIG_DIALOG_QSS)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)

        layout.addWidget(QLabel("DeepSeek API Key (一行一个，可填多个)"))
        layout.addWidget(QLabel("获取: platform.deepseek.com → API Keys → 创建"))
        key_input = QTextEdit()
        key_input.setPlaceholderText("sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
        key_input.setFixedHeight(80)
        layout.addWidget(key_input)

        budget_row = QHBoxLayout()
        budget_row.addWidget(QLabel("日预算 (¥)"))
        budget_input = QLineEdit("10.0")
        budget_row.addWidget(budget_input)
        layout.addLayout(budget_row)

        layout.addStretch()
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        save_btn = QPushButton("保存并启动")
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

        result = [False]
        budget_ref = [daily_budget]

        def save():
            raw = key_input.toPlainText().strip()
            keys = [k.strip() for k in raw.split("\n") if k.strip()]
            if not keys:
                return
            storage.set_setting("api_keys", json.dumps(keys))
            try:
                b = float(budget_input.text().strip())
                storage.set_setting("daily_budget", str(b))
                budget_ref[0] = b
            except ValueError:
                pass
            result[0] = True
            dialog.accept()

        save_btn.clicked.connect(save)
        dialog.exec()

        if not result[0]:
            return
        api_keys = get_keys(storage)
        daily_budget = budget_ref[0]

    window = FloatingWindow(storage, fetch_first_balance, api_keys, daily_budget)

    desktop = QApplication.primaryScreen().availableGeometry()
    window.move(desktop.width() - W - 20, desktop.height() // 2 - EXPANDED_H // 2)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
