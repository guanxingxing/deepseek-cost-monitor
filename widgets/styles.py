WINDOW_QSS = """
QWidget#floatingWindow {
    background-color: #1a1a28;
    border: 1px solid #2a2a3e;
}
QLabel {
    color: #d0d0d8;
    background: transparent;
}
QLabel#titleLabel {
    color: #6a6a8a;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 2px;
}
QLabel#balanceLabel {
    color: #ffffff;
    font-size: 28px;
    font-weight: 700;
}
QLabel#todayLabel {
    font-size: 12px;
    color: #9999aa;
}
QLabel#budgetLabel {
    font-size: 10px;
    color: #55556a;
}
QLabel#lastUpdate {
    font-size: 10px;
    color: #44445a;
}
QPushButton#closeBtn {
    background: transparent;
    color: #55556a;
    border: none;
    font-size: 13px;
    padding: 2px 6px;
}
QPushButton#closeBtn:hover {
    color: #ff5555;
    background: rgba(255, 85, 85, 25);
    border-radius: 4px;
}
QPushButton#configBtn {
    background: transparent;
    color: #55556a;
    border: none;
    font-size: 12px;
    padding: 2px 4px;
}
QPushButton#configBtn:hover {
    color: #9999bb;
    background: rgba(255, 255, 255, 10);
    border-radius: 4px;
}
QProgressBar {
    border: none;
    background: rgba(255, 255, 255, 8);
    border-radius: 4px;
    height: 6px;
    text-align: center;
    font-size: 9px;
    color: transparent;
}
QProgressBar::chunk {
    border-radius: 4px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #ff9944, stop:1 #ffaa66);
}
QProgressBar::chunk#chunkWarning {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #ff4444, stop:1 #ff6666);
}
"""

CONFIG_DIALOG_QSS = """
QDialog {
    background-color: #222236;
}
QDialog QLabel {
    color: #cccccc;
    font-size: 13px;
}
QDialog QLineEdit {
    background-color: #181828;
    color: #ffffff;
    border: 1px solid #3a3a5a;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
}
QDialog QLineEdit:focus {
    border-color: #5588ff;
}
QDialog QTextEdit {
    background-color: #181828;
    color: #ffffff;
    border: 1px solid #3a3a5a;
    border-radius: 6px;
    padding: 6px;
    font-size: 13px;
}
QDialog QTextEdit:focus {
    border-color: #5588ff;
}
QDialog QPushButton {
    background-color: #3a5cc8;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 8px 20px;
    font-size: 13px;
    font-weight: 600;
}
QDialog QPushButton:hover {
    background-color: #4a6cd8;
}
QDialog QPushButton:pressed {
    background-color: #2a4cb8;
}
QDialog QCheckBox {
    color: #cccccc;
    font-size: 13px;
    spacing: 8px;
}
QDialog QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 3px;
    border: 1px solid #3a3a5a;
    background-color: #181828;
}
QDialog QCheckBox::indicator:checked {
    background-color: #3a5cc8;
    border-color: #3a5cc8;
}
QDialog QSlider::groove:horizontal {
    height: 4px;
    background: #181828;
    border-radius: 2px;
}
QDialog QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background-color: #3a5cc8;
}
QDialog QSlider::sub-page:horizontal {
    background: #3a5cc8;
    border-radius: 2px;
}
"""
