import json
from datetime import datetime, date, timedelta

from PyQt6.QtCore import Qt, QTimer, QRectF, QPoint, QPropertyAnimation, QEasingCurve, pyqtProperty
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
    QSlider,
    QCheckBox,
    QApplication,
    QSystemTrayIcon,
    QMenu,
    QDialog,
    QLineEdit,
    QTextEdit,
)

from .styles import WINDOW_QSS, CONFIG_DIALOG_QSS
from core.cost_calc import calc_today_spend, calc_daily_spends

W = 240
COMPACT_H = 72
EXPANDED_H = 320


class MiniChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(72)
        self.data = []
        self.labels = []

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
        pts = []
        for i, val in enumerate(self.data):
            x = pad + i * step
            y = pad + ch - (val / max_val) * ch
            pts.append(QPoint(int(x), int(y)))
        pen = QPen(QColor("#ffaa66"), 1.5)
        painter.setPen(pen)
        for i in range(len(pts) - 1):
            painter.drawLine(pts[i], pts[i + 1])
        fill = QColor("#ffaa66")
        fill.setAlpha(25)
        painter.setBrush(fill)
        painter.setPen(Qt.PenStyle.NoPen)
        path = QPainterPath()
        path.moveTo(pts[0].x(), pad + ch)
        for p in pts:
            path.lineTo(p.x(), p.y())
        path.lineTo(pts[-1].x(), pad + ch)
        path.closeSubpath()
        painter.drawPath(path)
        painter.setPen(QPen(QColor("#44445a"), 1))
        f = QFont("Microsoft YaHei UI", 7)
        painter.setFont(f)
        for i, lbl in enumerate(self.labels):
            painter.drawText(int(pad + i * step) - 4, pad + ch + 14, lbl)


class FloatingWindow(QWidget):

    @pyqtProperty(int)
    def windowHeight(self):
        return self.height()

    @windowHeight.setter
    def windowHeight(self, h):
        self.setFixedHeight(int(h))
        self._apply_round_mask()

    def __init__(self, storage, fetch_fn, api_keys, daily_budget=10.0):
        super().__init__()
        self.storage = storage
        self.fetch_fn = fetch_fn
        self.api_keys = api_keys
        self.daily_budget = daily_budget
        self.current_balance = 0.0
        self.today_spend = 0.0

        self._expanded = True
        self._collapsible = self.storage.get_setting("collapsible", "1") == "1"
        self._anim = None

        self.setWindowTitle("DeepSeek Cost Monitor")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFixedWidth(W)
        self.setObjectName("floatingWindow")
        self.setStyleSheet(WINDOW_QSS)
        self._load_opacity()

        self.drag_pos = None
        self._build_ui()
        self._setup_tray()
        self._apply_round_mask()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(300000)

        QTimer.singleShot(500, self.refresh)

    def _load_opacity(self):
        try:
            self.setWindowOpacity(float(self.storage.get_setting("opacity", "0.7")))
        except (ValueError, TypeError):
            self.setWindowOpacity(0.7)

    def _apply_round_mask(self):
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 10, 10)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def _build_ui(self):
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(14, 6, 14, 10)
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

        self._today_row_widget = QWidget()
        tr = QHBoxLayout(self._today_row_widget)
        tr.setContentsMargins(0, 0, 0, 0)
        tr.addStretch()
        self.today_label = QLabel("今日已花")
        self.today_label.setObjectName("todayLabel")
        tr.addWidget(self.today_label)
        tr.addSpacing(6)
        self.today_amount = QLabel("¥ --.--")
        self.today_amount.setObjectName("todayAmount")
        self.today_amount.setStyleSheet("color: #ffaa66; font-size: 16px; font-weight: 600;")
        tr.addWidget(self.today_amount)
        tr.addStretch()
        self._layout.addWidget(self._today_row_widget)

        self._layout.addSpacing(4)

        self._progress_widget = QWidget()
        pw = QVBoxLayout(self._progress_widget)
        pw.setContentsMargins(0, 0, 0, 0)
        pw.setSpacing(2)
        self.progress = QProgressBar()
        self.progress.setObjectName("budgetBar")
        self.progress.setFixedHeight(6)
        self.progress.setTextVisible(False)
        pw.addWidget(self.progress)
        row = QHBoxLayout()
        row.addWidget(QLabel("日预算"))
        row.addStretch()
        self.budget_val = QLabel(f"¥{self.daily_budget:.2f}")
        self.budget_val.setObjectName("budgetLabel")
        row.addWidget(self.budget_val)
        pw.addLayout(row)
        self._layout.addWidget(self._progress_widget)

        self._layout.addSpacing(2)

        self.chart = MiniChart()
        self._layout.addWidget(self.chart)

        self._layout.addStretch()

        self.update_label = QLabel("等待首次更新...")
        self.update_label.setObjectName("lastUpdate")
        self.update_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self.update_label)

    def _set_expanded(self, expanded):
        self._expanded = expanded
        self._today_row_widget.setVisible(expanded)
        self._progress_widget.setVisible(expanded)
        self.chart.setVisible(expanded)
        self.update_label.setVisible(expanded)

    def _animate_to_height(self, target_h):
        if self._anim:
            self._anim.stop()
        self._anim = QPropertyAnimation(self, b"windowHeight")
        self._anim.setDuration(200)
        self._anim.setStartValue(self.height())
        self._anim.setEndValue(target_h)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(lambda: self._set_expanded(target_h == EXPANDED_H))
        self._anim.start()

    def enterEvent(self, event):
        if self._collapsible and not self._expanded:
            self._set_expanded(True)
            self._animate_to_height(EXPANDED_H)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._collapsible and self._expanded:
            QTimer.singleShot(2000, self._check_collapse)
        super().leaveEvent(event)

    def _check_collapse(self):
        if not self._collapsible or not self._expanded:
            return
        gp = self.mapFromGlobal(QCursor.pos())
        if not self.rect().contains(gp):
            self._set_expanded(False)
            self._animate_to_height(COMPACT_H)

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        pm = QPixmap(16, 16)
        pm.fill(QColor("#ffaa66"))
        self.tray.setIcon(QIcon(pm))
        m = QMenu()
        m.addAction("显示").triggered.connect(self._show_and_expand)
        m.addAction("退出").triggered.connect(QApplication.quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(
            lambda r: self._show_and_expand() if r == QSystemTrayIcon.ActivationReason.DoubleClick else None
        )
        self.tray.show()

    def _show_and_expand(self):
        self.show()
        self.raise_()
        if self._collapsible:
            self._set_expanded(True)
            self._animate_to_height(EXPANDED_H)

    def _on_config(self):
        d = QDialog(self)
        d.setWindowTitle("设置")
        d.setFixedSize(440, 400)
        d.setStyleSheet(CONFIG_DIALOG_QSS)
        lay = QVBoxLayout(d)
        lay.setSpacing(12)

        lay.addWidget(QLabel("DeepSeek API Key (一行一个)"))
        ki = QTextEdit()
        ki.setPlainText("\n".join(self.api_keys))
        ki.setFixedHeight(70)
        lay.addWidget(ki)

        br = QHBoxLayout()
        br.addWidget(QLabel("日预算 (¥)"))
        bi = QLineEdit(str(self.daily_budget))
        bi.setFixedWidth(100)
        br.addWidget(bi)
        br.addStretch()
        lay.addLayout(br)

        lay.addWidget(QLabel("窗口透明度"))
        opacity_slider = QSlider(Qt.Orientation.Horizontal)
        opacity_slider.setRange(20, 100)
        opacity_slider.setValue(int(self.windowOpacity() * 100))
        opacity_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        opacity_slider.setTickInterval(10)
        op_label = QLabel(f"{opacity_slider.value()}%")
        op_row = QHBoxLayout()
        op_row.addWidget(opacity_slider)
        op_row.addWidget(op_label)
        lay.addLayout(op_row)

        collapse_cb = QCheckBox("鼠标离开时自动收缩")
        collapse_cb.setChecked(self._collapsible)
        lay.addWidget(collapse_cb)

        opacity_slider.valueChanged.connect(lambda v: op_label.setText(f"{v}%"))

        lay.addStretch()
        hb = QHBoxLayout()
        hb.addStretch()
        sb = QPushButton("保存")
        hb.addWidget(sb)
        lay.addLayout(hb)

        def save():
            raw = ki.toPlainText().strip()
            keys = [k.strip() for k in raw.split("\n") if k.strip()]
            if keys:
                self.api_keys = keys
                self.storage.set_setting("api_keys", json.dumps(keys))
            try:
                b = float(bi.text().strip())
                self.daily_budget = b
                self.storage.set_setting("daily_budget", str(b))
                self.budget_val.setText(f"¥{b:.2f}")
            except:
                pass
            op = opacity_slider.value() / 100.0
            self.setWindowOpacity(op)
            self.storage.set_setting("opacity", str(op))
            self._collapsible = collapse_cb.isChecked()
            self.storage.set_setting("collapsible", "1" if self._collapsible else "0")
            d.accept()
            self.refresh()

        sb.clicked.connect(save)
        d.exec()

    def refresh(self):
        if not self.api_keys:
            self.update_label.setText("未配置 API Key")
            return
        try:
            bal, cur = self.fetch_fn(self.api_keys)
            self.storage.save_snapshot(bal, cur)
            self.current_balance = bal
            self.today_spend = calc_today_spend(self.storage)
            self._update_ui()
        except Exception as e:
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

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self.drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_pos = None
