import logging
import os
import sys
from datetime import datetime, date, timedelta

from PyQt6.QtCore import Qt, QTimer, QRectF, QPoint
from PyQt6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QFont,
    QPainterPath,
    QRegion,
    QIcon,
    QPixmap,
    QCursor,
)
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QProgressBar,
    QApplication,
    QSystemTrayIcon,
    QMenu,
    QToolTip,
)

from .styles import WINDOW_QSS
from .dialogs import ConfigDialog
from core.cost_calc import calc_today_spend, calc_daily_spends

logger = logging.getLogger(__name__)

W = 240
H_MIN = 72
H_DEFAULT = 320
H_BARRIER_1 = 110  # below this: only title+balance
H_BARRIER_2 = 190  # below this: +today+progress, no chart
RESIZE_MARGIN = 10


class MiniChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(72)
        self.setMouseTracking(True)
        self.data = []
        self.labels = []
        self._pts = []
        self._hover_idx = -1

    def set_data(self, daily_spends):
        self.data = [s for _, s in daily_spends]
        wd = ["一", "二", "三", "四", "五", "六", "日"]
        today = date.today()
        self.labels = [wd[(today - timedelta(days=i)).weekday()] for i in range(len(daily_spends) - 1, -1, -1)]
        self.update()

    def paintEvent(self, event):
        if not self.data or len(self.data) < 2:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        h = self.height()
        pad = 4
        cw = w - pad * 2
        ch = h - pad * 2 - 14
        max_val = max(self.data) if max(self.data) > 0 else 1
        n = len(self.data)
        step = cw / (n - 1)
        self._pts = []
        for i, val in enumerate(self.data):
            x = pad + i * step
            y = pad + ch - (val / max_val) * ch
            self._pts.append(QPoint(int(x), int(y)))
        pen = QPen(QColor("#ffaa66"), 1.5)
        painter.setPen(pen)
        for i in range(len(self._pts) - 1):
            painter.drawLine(self._pts[i], self._pts[i + 1])
        fill = QColor("#ffaa66")
        fill.setAlpha(25)
        painter.setBrush(fill)
        painter.setPen(Qt.PenStyle.NoPen)
        path = QPainterPath()
        path.moveTo(self._pts[0].x(), pad + ch)
        for p in self._pts:
            path.lineTo(p.x(), p.y())
        path.lineTo(self._pts[-1].x(), pad + ch)
        path.closeSubpath()
        painter.drawPath(path)
        if self._hover_idx >= 0:
            hp = self._pts[self._hover_idx]
            painter.setBrush(QColor("#ffaa66"))
            painter.setPen(QPen(QColor("#ffaa66"), 1))
            painter.drawEllipse(hp, 3, 3)
        painter.setPen(QPen(QColor("#44445a"), 1))
        f = QFont("Microsoft YaHei UI", 7)
        painter.setFont(f)
        for i, lbl in enumerate(self.labels):
            painter.drawText(int(pad + i * step) - 4, pad + ch + 14, lbl)

    def mouseMoveEvent(self, event):
        if not self._pts:
            return
        mx = int(event.position().x())
        best = 0
        best_dist = float("inf")
        for i, pt in enumerate(self._pts):
            d = abs(pt.x() - mx)
            if d < best_dist:
                best_dist = d
                best = i
        if best != self._hover_idx:
            self._hover_idx = best
            self.update()
        gp = event.globalPosition().toPoint()
        QToolTip.showText(gp + QPoint(0, -24), f"\u00a5{self.data[self._hover_idx]:.2f}", self)

    def leaveEvent(self, event):
        if self._hover_idx >= 0:
            self._hover_idx = -1
            self.update()
        QToolTip.hideText()


class FloatingWindow(QWidget):
    def __init__(self, storage, fetch_fn, api_keys, daily_budget=10.0):
        super().__init__()
        self.storage = storage
        self.fetch_fn = fetch_fn
        self.api_keys = api_keys
        self.daily_budget = daily_budget
        self.current_balance = 0.0
        self.today_spend = 0.0
        self._warned = False
        self._last_notified_date = None
        self._resizing = False
        self._resize_start_y = 0
        self._resize_start_h = 0
        self._dragging = False
        self._drag_pos = None

        self.setWindowTitle("DeepSeek Cost Monitor")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFixedWidth(W)
        self.setMinimumHeight(H_MIN)
        self.setMaximumHeight(600)
        self.resize(W, H_DEFAULT)
        self.setObjectName("floatingWindow")
        self.setStyleSheet(WINDOW_QSS)
        self._load_opacity()

        self._build_ui()
        self._setup_tray()
        self._update_layout()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(300000)

        QTimer.singleShot(500, self.refresh)

    def _load_opacity(self):
        try:
            self.setWindowOpacity(float(self.storage.get_setting("opacity", "0.7")))
        except (ValueError, TypeError):
            self.setWindowOpacity(0.7)

    def _apply_round_mask(self, w=None, h=None):
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w or self.width(), h or self.height()), 10, 10)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def _build_ui(self):
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(14, 6, 14, 0)
        self._layout.setSpacing(4)

        title_row = QHBoxLayout()
        title_label = QLabel("DEEPSEEK MONITOR")
        title_label.setObjectName("titleLabel")
        title_row.addWidget(title_label)
        title_row.addStretch()
        self.config_btn = QPushButton("⚙")
        self.config_btn.setObjectName("configBtn")
        self.config_btn.setFixedSize(20, 20)
        self.config_btn.clicked.connect(self._on_config)
        title_row.addWidget(self.config_btn)
        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setFixedSize(20, 20)
        self.close_btn.clicked.connect(self.hide)
        title_row.addWidget(self.close_btn)
        self._layout.addLayout(title_row)

        self._layout.addSpacing(2)

        row = QHBoxLayout()
        row.addStretch()
        self.balance_label = QLabel("¥ --.--")
        self.balance_label.setObjectName("balanceLabel")
        row.addWidget(self.balance_label)
        row.addStretch()
        self._layout.addLayout(row)

        self._section_mid = QWidget()
        sm = QVBoxLayout(self._section_mid)
        sm.setContentsMargins(0, 0, 0, 0)
        sm.setSpacing(4)

        row = QHBoxLayout()
        row.addStretch()
        self.today_label = QLabel("今日已花")
        self.today_label.setObjectName("todayLabel")
        row.addWidget(self.today_label)
        row.addSpacing(6)
        self.today_amount = QLabel("¥ --.--")
        self.today_amount.setObjectName("todayAmount")
        self.today_amount.setStyleSheet("color: #ffaa66; font-size: 16px; font-weight: 600;")
        row.addWidget(self.today_amount)
        row.addStretch()
        sm.addLayout(row)

        self.progress = QProgressBar()
        self.progress.setObjectName("budgetBar")
        self.progress.setFixedHeight(6)
        self.progress.setTextVisible(False)
        sm.addWidget(self.progress)

        row = QHBoxLayout()
        row.addWidget(QLabel("日预算"))
        row.addStretch()
        self.budget_val = QLabel(f"¥{self.daily_budget:.2f}")
        self.budget_val.setObjectName("budgetLabel")
        row.addWidget(self.budget_val)
        sm.addLayout(row)

        self._layout.addWidget(self._section_mid)

        self._section_chart = QWidget()
        sc = QVBoxLayout(self._section_chart)
        sc.setContentsMargins(0, 0, 0, 0)
        sc.setSpacing(0)
        self.chart = MiniChart()
        sc.addWidget(self.chart)
        sc.addStretch()
        self._layout.addWidget(self._section_chart)

        self._layout.addStretch()

        self.update_label = QLabel("等待首次更新...")
        self.update_label.setObjectName("lastUpdate")
        self.update_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self.update_label)

        self._resize_grip = QWidget(self)
        self._resize_grip.setFixedHeight(RESIZE_MARGIN)
        self._resize_grip.setCursor(Qt.CursorShape.SizeVerCursor)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_round_mask(self.width(), self.height())
        self._update_layout()
        self._resize_grip.setGeometry(0, self.height() - RESIZE_MARGIN, self.width(), RESIZE_MARGIN)

    def _update_layout(self):
        h = self.height()
        show_mid = h >= H_BARRIER_1
        show_chart = h >= H_BARRIER_2
        self._section_mid.setVisible(show_mid)
        self._section_chart.setVisible(show_chart)
        self.update_label.setVisible(show_chart)

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        icon = self._load_icon()
        if icon:
            self.tray.setIcon(icon)
        else:
            pm = QPixmap(16, 16)
            pm.fill(QColor("#ffaa66"))
            self.tray.setIcon(QIcon(pm))
        m = QMenu()
        m.addAction("显示").triggered.connect(self._show_and_raise)
        m.addAction("退出").triggered.connect(QApplication.quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(
            lambda r: self._show_and_raise() if r == QSystemTrayIcon.ActivationReason.DoubleClick else None
        )
        self.tray.show()

    def _load_icon(self):
        bases = []
        if getattr(sys, "frozen", False):
            bases.append(sys._MEIPASS)
        bases.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
        for base in bases:
            p = os.path.join(base, "app_icon.png")
            if os.path.isfile(p):
                return QIcon(p)
        return None

    def _show_and_raise(self):
        self.show()
        self.raise_()

    def _on_config(self):
        notify_enabled = self.storage.get_setting("notify_enabled", "1") == "1"
        dlg = ConfigDialog(
            storage=self.storage,
            api_keys=self.api_keys,
            daily_budget=self.daily_budget,
            opacity=self.windowOpacity(),
            notify_enabled=notify_enabled,
            parent=self,
        )
        if dlg.exec() == ConfigDialog.DialogCode.Accepted and dlg.saved:
            self.api_keys = dlg.result_api_keys
            self.daily_budget = dlg.result_daily_budget
            self.setWindowOpacity(dlg.result_opacity)
            self.budget_val.setText(f"¥{self.daily_budget:.2f}")
            self.refresh()

    def refresh(self):
        if not self.api_keys:
            logger.warning("refresh called but no API keys configured")
            self.update_label.setText("未配置 API Key")
            return
        try:
            bal, cur = self.fetch_fn(self.api_keys)
            self.storage.save_snapshot(bal, cur)
            self.current_balance = bal
            self.today_spend = calc_today_spend(self.storage)
            self._update_ui()
        except Exception as e:
            logger.error("refresh failed: %s", e)
            self.update_label.setText(f"失败: {str(e)[:35]}")

    def _update_ui(self):
        self.balance_label.setText(f"¥{self.current_balance:.2f}")
        warn = self.today_spend > self.daily_budget
        self.today_amount.setStyleSheet(
            f"color: {'#ff5555' if warn else '#ffaa66'}; font-size: 16px; font-weight: 600;"
        )
        self.today_amount.setText(f"¥{self.today_spend:.2f}")
        pct = min(int(self.today_spend / self.daily_budget * 100), 100) if self.daily_budget > 0 else 0
        self.progress.setValue(pct)
        c = "#ff5555" if warn else "#ffaa66"
        self.progress.setStyleSheet(
            f"QProgressBar{{border:none;background:rgba(255,255,255,8);border-radius:4px;height:6px;}}"
            f"QProgressBar::chunk{{border-radius:4px;background:{c};}}"
        )
        self.chart.set_data(calc_daily_spends(self.storage, 7))
        self.update_label.setText(f"更新于 {datetime.now().strftime('%H:%M:%S')}")

        today_str = date.today().isoformat()
        if warn:
            if not self._warned or self._last_notified_date != today_str:
                self._warned = True
                self._last_notified_date = today_str
                self._send_notification()
        else:
            self._warned = False

    def _send_notification(self):
        enabled = self.storage.get_setting("notify_enabled", "1")
        if enabled != "1":
            return
        self.tray.showMessage(
            "DeepSeek Cost Monitor",
            f"日预算 ¥{self.daily_budget:.2f} 已超出\n当前花费 ¥{self.today_spend:.2f}",
            QIcon(self.tray.icon()),
            8000,
        )

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        y = event.position().y()
        if y >= self.height() - RESIZE_MARGIN:
            self._resizing = True
            self._resize_start_y = int(event.globalPosition().y())
            self._resize_start_h = self.height()
            event.accept()
            return
        self._dragging = True
        self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        event.accept()

    def mouseMoveEvent(self, event):
        if self._resizing:
            dy = int(event.globalPosition().y()) - self._resize_start_y
            new_h = max(H_MIN, min(600, self._resize_start_h + dy))
            self.resize(W, new_h)
            event.accept()
            return
        if self._dragging and self._drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._resizing = False
        self._dragging = False
        self._drag_pos = None
