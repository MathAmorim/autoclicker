from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QFileDialog, QLabel
)
from PyQt6.QtGui import QTextCursor, QColor
from PyQt6.QtCore import Qt

class LogPanel(QWidget):
    """Panel displaying application execution log with level-based color styling."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)

        # Title
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("<b>Log de Atividades</b>", self))
        header_layout.addStretch()
        
        self.btn_clear = QPushButton("Limpar Console", self)
        self.btn_save = QPushButton("Salvar Log", self)
        header_layout.addWidget(self.btn_clear)
        header_layout.addWidget(self.btn_save)
        layout.addLayout(header_layout)

        # QTextEdit Console
        self.console = QTextEdit(self)
        self.console.setReadOnly(True)
        self.console.setPlaceholderText("Os eventos da automação serão listados aqui...")
        layout.addWidget(self.console)

        # Connect signals
        self.btn_clear.clicked.connect(self.clear_logs)
        self.btn_save.clicked.connect(self.save_logs_file)

    def log(self, level: str, message: str):
        """Adds a log entry with level colorization and timestamp."""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        # Color mapping based on log level
        color = "#cdd6f4"  # Default gray-white (Catppuccin Text)
        lvl_tag = "[INFO]"
        
        lvl = level.lower().strip()
        if lvl == 'warning':
            color = "#f9e2af"  # Yellow (Catppuccin Yellow)
            lvl_tag = "[AVISO]"
        elif lvl == 'error':
            color = "#f38ba8"  # Red (Catppuccin Red)
            lvl_tag = "[ERRO]"
        elif lvl == 'success':
            color = "#a6e3a1"  # Green (Catppuccin Green)
            lvl_tag = "[SUCESSO]"

        html_msg = f'<font color="#89b4fa">[{timestamp}]</font> <font color="{color}"><b>{lvl_tag}</b> {message}</font>'
        self.console.append(html_msg)
        
        # Auto-scroll to the bottom
        self.console.moveCursor(QTextCursor.MoveOperation.End)

    def clear_logs(self):
        self.console.clear()

    def save_logs_file(self):
        """Saves current console text to a log file selected by the user."""
        content = self.console.toPlainText()
        if not content:
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self, "Salvar Log de Atividades", "", "Arquivos de Log (*.log);;Todos os Arquivos (*)"
        )
        if filepath:
            try:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.log('success', f"Log salvo com sucesso em: {filepath}")
            except Exception as e:
                self.log('error', f"Falha ao salvar arquivo de log: {str(e)}")
