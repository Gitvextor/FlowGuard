"""Calm, high-contrast palette and native focus states."""

import re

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
QPushButton#primaryButton:disabled { color: #647366; background: #E6EBE3; border-color: #D4DDCE; }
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

# Matching swatches for the original sage and warm hen themes.
HEN_COLORS = {
    "#F7F8F3": "#FFF9EE",
    "#233D31": "#48332B",
    "#ECF0E7": "#F7E8D2",
    "#DDE4D8": "#E5D1B6",
    "#E0E6DC": "#EADBC8",
    "#EAF1E4": "#FCEACD",
    "#D3E1CC": "#EBCFA6",
    "#F0F3EB": "#F8EFDF",
    "#23745B": "#97432E",
    "#66836C": "#846142",
    "#627568": "#75604E",
    "#68796C": "#77624F",
    "#215C46": "#703C25",
    "#DDE8D6": "#F1D7B4",
    "#35654E": "#713D2F",
    "#E7EDDE": "#F7E1C9",
    "#526D58": "#755137",
    "#215E44": "#783D23",
    "#F3EEDB": "#FBE7CA",
    "#6D582B": "#6D4724",
    "#A44635": "#9C3442",
    "#FCFDF9": "#FFFDF8",
    "#CED9CB": "#D6BDA4",
    "#D7E8D0": "#F1D2AA",
    "#458669": "#AD6140",
    "#D4DDCE": "#DDC7AE",
    "#F9FBF5": "#FFF9EF",
    "#E5EDDE": "#F6E4CF",
    "#91A08E": "#A08E81",
    "#E1E6DD": "#E6D8C8",
    "#F1F4ED": "#F4EBE0",
    "#195B46": "#783425",
    "#647366": "#756352",
    "#E6EBE3": "#EEE1D1",
    "#356B50": "#874731",
    "#E6EEDC": "#F5E2C9",
    "#96A38F": "#A18D79",
    "#EDF0E8": "#F3E9DC",
    "#E5EDDF": "#F9E4C8",
    "#204B37": "#593525",
    "#CCD8C6": "#DBC3A7",
    "#9AA69B": "#AD947B",
    "#E3E9DF": "#EEDCC4",
    "#96702C": "#866017",
    "#B35D49": "#AA3549",
    "#68756C": "#796855",
    "#F4F7EB": "#FFF5E3",
}

HEN_STYLE = re.sub(r"#[0-9A-F]{6}", lambda match: HEN_COLORS[match[0]], STYLE)
