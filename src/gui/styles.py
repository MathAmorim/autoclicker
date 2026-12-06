DARK_THEME_QSS = """
/* Global Styles */
QWidget {
    background-color: #181825;
    color: #cdd6f4;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}

/* ScrollBars */
QScrollBar:vertical {
    border: none;
    background: #1e1e2e;
    width: 10px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #45475a;
    min-height: 20px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #585b70;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}

/* Tabs */
QTabWidget::pane {
    border: 1px solid #313244;
    border-radius: 6px;
    background-color: #1e1e2e;
    top: -1px;
}

QTabBar::tab {
    background: #11111b;
    border: 1px solid #313244;
    border-bottom-color: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 8px 16px;
    margin-right: 2px;
    color: #a6adc8;
}

QTabBar::tab:selected {
    background: #1e1e2e;
    border-color: #313244;
    color: #89b4fa;
    font-weight: bold;
}

QTabBar::tab:hover {
    background: #313244;
    color: #cdd6f4;
}

/* GroupBox */
QGroupBox {
    border: 1px solid #313244;
    border-radius: 6px;
    margin-top: 12px;
    font-weight: bold;
    padding-top: 15px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
    color: #89b4fa;
}

/* Buttons */
QPushButton {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 12px;
    min-height: 20px;
    color: #cdd6f4;
}

QPushButton:hover {
    background-color: #45475a;
    border-color: #585b70;
}

QPushButton:pressed {
    background-color: #11111b;
}

QPushButton:disabled {
    background-color: #181825;
    border-color: #313244;
    color: #585b70;
}

/* Accent Buttons */
QPushButton#btn_start {
    background-color: #2e7d32;
    border: 1px solid #388e3c;
    color: white;
    font-weight: bold;
    font-size: 14px;
}
QPushButton#btn_start:hover {
    background-color: #4caf50;
    border-color: #81c784;
}
QPushButton#btn_start:pressed {
    background-color: #1b5e20;
}

QPushButton#btn_stop {
    background-color: #c62828;
    border: 1px solid #d32f2f;
    color: white;
    font-weight: bold;
    font-size: 14px;
}
QPushButton#btn_stop:hover {
    background-color: #f44336;
    border-color: #e57373;
}
QPushButton#btn_stop:pressed {
    background-color: #b71c1c;
}

QPushButton#btn_pause {
    background-color: #e65100;
    border: 1px solid #f57c00;
    color: white;
    font-weight: bold;
    font-size: 14px;
}
QPushButton#btn_pause:hover {
    background-color: #ff9800;
    border-color: #ffb74d;
}
QPushButton#btn_pause:pressed {
    background-color: #e65100;
}

/* Inputs (LineEdits, SpinBoxes, ComboBoxes) */
QLineEdit, QComboBox {
    background-color: #11111b;
    border: 1px solid #313244;
    border-radius: 4px;
    padding: 4px 8px;
    color: #cdd6f4;
}

QSpinBox, QDoubleSpinBox {
    background-color: #11111b;
    border: 1px solid #313244;
    border-radius: 4px;
    padding: 4px 20px 4px 8px;
    color: #cdd6f4;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border: 1px solid #89b4fa;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left-width: 1px;
    border-left-color: #313244;
    border-left-style: solid;
}

QComboBox QAbstractItemView {
    background-color: #11111b;
    border: 1px solid #313244;
    selection-background-color: #313244;
    selection-color: #89b4fa;
}

/* Labels */
QLabel {
    color: #cdd6f4;
}

/* ListWidget & TableWidget */
QListWidget, QTableWidget {
    background-color: #11111b;
    border: 1px solid #313244;
    border-radius: 6px;
    gridline-color: #313244;
}

QListWidget::item:selected, QTableWidget::item:selected {
    background-color: #313244;
    color: #89b4fa;
}

/* Header for tables */
QHeaderView::section {
    background-color: #11111b;
    color: #a6adc8;
    padding: 4px;
    border: 1px solid #313244;
}

/* TextEdit / Console Log */
QTextEdit {
    background-color: #11111b;
    border: 1px solid #313244;
    border-radius: 6px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
}
"""
