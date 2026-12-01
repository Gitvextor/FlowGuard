"""Calm, high-contrast palette and native focus states."""

STYLE = """
QMainWindow, QScrollArea, QWidget { background: #F7F8F3; color: #233D31; font-family: 'Microsoft YaHei UI', 'Segoe UI'; font-size: 13px; }
QLabel { background: transparent; }
QFrame#sidebar { background: #ECF0E7; border-right: 1px solid #DDE4D8; }
QFrame#card { background: white; border: 1px solid #E0E6DC; border-radius: 16px; }
QFrame#anchorCard { background: #EAF1E4; border: 1px solid #D3E1CC; border-radius: 16px; }
QFrame#metric { background: #F0F3EB; border-radius: 10px; }
QLabel#logo { background: #23745B; color: white; border-radius: 14px; font-size: 27px; }
QLabel#brand { font-size: 20px; font-weight: 700; }
QLabel#title { font-size: 28px; font-weight: 600; }
QLabel#eyebrow { color: #66836C; font-size: 10px; font-weight: 600; letter-spacing: 2px; }
QLabel#muted { color: #627568; font-size: 12px; }
QLabel#small, QLabel#footer { color: #68796C; font-size: 11px; }
QLabel#navActive { color: #215C46; font-weight: 600; background: #DDE8D6; border-radius: 8px; padding: 11px 8px; }
QLabel#badge { color: #35654E; background: #E7EDDE; border-radius: 12px; padding: 7px 12px; font-size: 11px; }
QLabel#sectionLabel { color: #526D58; font-size: 12px; font-weight: 600; }
QLabel#metricValue { font-family: 'Segoe UI'; font-size: 23px; font-weight: 600; }
QLabel#stateValue { font-size: 25px; font-weight: 600; }
QLabel#anchorTitle { font-family: 'Segoe UI'; font-size: 22px; font-weight: 600; padding-bottom: 5px; }
QLabel#anchorValue { font-size: 13px; font-weight: 600; }
QLabel#anchorNext { color: #215E44; font-size: 13px; font-weight: 600; }
QLabel#context { font-size: 12px; font-weight: 600; }
QLabel#notice { background: #F3EEDB; color: #6D582B; border-radius: 8px; padding: 10px 14px; }
QLabel#error { color: #A44635; }
QLabel#dialogTitle { font-size: 20px; font-weight: 600; padding: 10px 0; }
QLineEdit, QComboBox { background: #FCFDF9; border: 1px solid #CED9CB; border-radius: 8px; padding: 9px 10px; selection-background-color: #D7E8D0; selection-color: #233D31; }
QLineEdit:focus, QComboBox:focus { border: 2px solid #458669; }
QComboBox { font-size: 11px; min-width: 175px; padding: 6px 10px; }
QComboBox QAbstractItemView { background: white; selection-background-color: #DDE8D6; selection-color: #233D31; }
QPushButton { border: 1px solid #D4DDCE; border-radius: 8px; padding: 9px 13px; background: #F9FBF5; font-weight: 500; }
QPushButton:hover { background: #E5EDDE; }
QPushButton:focus { border: 2px solid #458669; }
QPushButton:disabled { color: #91A08E; border-color: #E1E6DD; background: #F1F4ED; }
QPushButton#primaryButton { color: white; background: #23745B; border-color: #23745B; font-weight: 600; padding: 10px 22px; }
QPushButton#primaryButton:hover { background: #195B46; }
QPushButton#textButton { color: #356B50; border: none; background: transparent; padding: 6px 8px; font-size: 11px; }
QPushButton#textButton:hover { background: #E6EEDC; }
QPushButton#textButton:disabled { color: #96A38F; }
QListWidget { background: transparent; border: none; outline: none; font-size: 12px; }
QListWidget::item { padding: 10px 8px; border-bottom: 1px solid #EDF0E8; }
QListWidget::item:selected { background: #E5EDDF; color: #204B37; border-radius: 6px; }
QScrollBar:vertical { width: 9px; background: transparent; }
QScrollBar::handle:vertical { background: #CCD8C6; border-radius: 4px; min-height: 28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QDialog { background: #F7F8F3; }
QCheckBox { spacing: 8px; }
"""
