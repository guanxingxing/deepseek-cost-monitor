import json
import logging
import os
import sys

from PyQt6.QtWidgets import QApplication

from core.balance_api import fetch_first_balance
from core.storage import Storage
from widgets.dialogs import ConfigDialog
from widgets.floating_window import FloatingWindow, W, H_DEFAULT

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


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
        dlg = ConfigDialog(
            storage=storage,
            api_keys=api_keys,
            daily_budget=daily_budget,
            opacity=0.7,
            first_run=True,
        )
        dlg.exec()
        if not dlg.saved:
            return
        api_keys = dlg.result_api_keys
        daily_budget = dlg.result_daily_budget

    window = FloatingWindow(storage, fetch_first_balance, api_keys, daily_budget)

    desktop = QApplication.primaryScreen().availableGeometry()
    window.move(desktop.width() - W - 20, desktop.height() // 2 - H_DEFAULT // 2)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
