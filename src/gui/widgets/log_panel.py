from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QFileDialog, QLabel
)
from PyQt6.QtGui import QTextCursor
from PyQt6.QtCore import Qt, pyqtSignal

class LogPanel(QWidget):
    """Collapsible panel displaying lifecycle, warning, and error logs with a bounded line limit."""

    toggled = pyqtSignal(bool)  # True when expanded, False when collapsed
    MAX_LOG_LINES = 300

    def __init__(self, parent=None):
        super().__init__(parent)
        self._expanded = False
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(4)

        # Header with collapse/expand toggle
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        self.btn_toggle = QPushButton("▶ Log de Eventos (Oculto)", self)
        self.btn_toggle.setFlat(True)
        self.btn_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle.setStyleSheet(
            "QPushButton { text-align: left; font-weight: bold; border: none; "
            "background: transparent; color: #89b4fa; padding: 2px 4px; }"
            "QPushButton:hover { color: #b4befe; }"
        )
        header_layout.addWidget(self.btn_toggle)
        header_layout.addStretch()

        self.btn_clear = QPushButton("Limpar", self)
        self.btn_save = QPushButton("Salvar Log", self)
        header_layout.addWidget(self.btn_clear)
        header_layout.addWidget(self.btn_save)
        layout.addLayout(header_layout)

        # QTextEdit Console with hard block limit to avoid unbounded memory growth
        self.console = QTextEdit(self)
        self.console.setReadOnly(True)
        self.console.document().setMaximumBlockCount(self.MAX_LOG_LINES)
        self.console.setPlaceholderText("Eventos de status, avisos e erros serão listados aqui...")
        layout.addWidget(self.console)

        # Connect signals
        self.btn_toggle.clicked.connect(self.toggle_expanded)
        self.btn_clear.clicked.connect(self.clear_logs)
        self.btn_save.clicked.connect(self.save_logs_file)

        # Start collapsed by default (Option A)
        self.set_expanded(False)

    def toggle_expanded(self):
        self.set_expanded(not self._expanded)

    def set_expanded(self, expanded: bool):
        self._expanded = expanded
        self.console.setVisible(expanded)
        self.btn_clear.setVisible(expanded)
        self.btn_save.setVisible(expanded)

        if expanded:
            self.btn_toggle.setText("▼ Log de Eventos")
            self.setMinimumHeight(110)
            self.setMaximumHeight(16777215)
        else:
            self.btn_toggle.setText("▶ Log de Eventos (Oculto)")
            self.setMinimumHeight(34)
            self.setMaximumHeight(34)

        self.toggled.emit(expanded)

    def is_expanded(self) -> bool:
        return self._expanded

    def log(self, level: str, message: str):
        """Adds a log entry with level colorization and timestamp."""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        color = "#cdd6f4"  # Default gray-white (Catppuccin Text)
        lvl_tag = "[INFO]"

        lvl = level.lower().strip()
        if lvl == 'warning':
            color = "#f9e2af"  # Yellow
            lvl_tag = "[AVISO]"
        elif lvl == 'error':
            color = "#f38ba8"  # Red
            lvl_tag = "[ERRO]"
        elif lvl == 'success':
            color = "#a6e3a1"  # Green
            lvl_tag = "[SUCESSO]"

        html_msg = f'<font color="#89b4fa">[{timestamp}]</font> <font color="{color}"><b>{lvl_tag}</b> {message}</font>'
        self.console.append(html_msg)
        self.console.moveCursor(QTextCursor.MoveOperation.End)

    def clear_logs(self):
        self.console.clear()

    def save_logs_file(self):
        """Saves current console text to a log file selected by the user."""
        content = self.console.toPlainText()
        if not content:
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self, "Salvar Log de Eventos", "", "Arquivos de Log (*.log);;Todos os Arquivos (*)"
        )
        if filepath:
            try:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.log('success', f"Log salvo com sucesso em: {filepath}")
            except Exception as e:
                self.log('error', f"Falha ao salvar arquivo de log: {str(e)}")
