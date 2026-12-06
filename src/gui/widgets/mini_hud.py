from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, pyqtSignal, QPoint


class MiniHudWindow(QWidget):
    """Compact Always-on-Top draggable HUD displaying live status, stats, and quick controls."""

    start_clicked = pyqtSignal()
    pause_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()
    restore_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_pos: QPoint | None = None
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFixedWidth(250)
        self.setStyleSheet(
            "QWidget#mini_hud_root { background-color: #181825; border: 1px solid #89b4fa; border-radius: 8px; }"
            "QLabel { color: #cdd6f4; font-family: 'Segoe UI'; font-size: 11px; background: transparent; }"
            "QPushButton { background-color: #313244; color: #cdd6f4; border: 1px solid #45475a; "
            "border-radius: 4px; padding: 3px 6px; font-size: 11px; font-weight: bold; }"
            "QPushButton:hover { background-color: #45475a; }"
            "QPushButton:disabled { color: #585b70; background-color: #1e1e2e; }"
        )
        self.setObjectName("mini_hud_root")
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)

        # Header row (Status + Restore button)
        header = QHBoxLayout()
        self.lbl_status = QLabel("● <b>PARADO</b>", self)
        self.lbl_status.setStyleSheet("color: #f38ba8; font-size: 12px;")

        self.btn_restore = QPushButton("Abrir", self)
        self.btn_restore.setToolTip("Restaurar janela principal")
        self.btn_restore.setFixedHeight(22)
        self.btn_restore.clicked.connect(self.restore_clicked.emit)

        header.addWidget(self.lbl_status)
        header.addStretch()
        header.addWidget(self.btn_restore)
        layout.addLayout(header)

        # Stats row
        self.lbl_stats = QLabel("Ações: 0 | Ciclos: 0 | 00:00 | 0.0/s", self)
        self.lbl_stats.setStyleSheet("color: #a6adc8; font-family: Consolas; font-size: 10px;")
        layout.addWidget(self.lbl_stats)

        # Controls row
        controls = QHBoxLayout()
        controls.setSpacing(6)

        self.btn_start = QPushButton("Iniciar", self)
        self.btn_start.setStyleSheet("background-color: #2e7d32; color: white; border: none;")
        self.btn_start.clicked.connect(self.start_clicked.emit)

        self.btn_pause = QPushButton("Pausar", self)
        self.btn_pause.setStyleSheet("background-color: #e65100; color: white; border: none;")
        self.btn_pause.setEnabled(False)
        self.btn_pause.clicked.connect(self.pause_clicked.emit)

        self.btn_stop = QPushButton("Parar", self)
        self.btn_stop.setStyleSheet("background-color: #c62828; color: white; border: none;")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_clicked.emit)

        controls.addWidget(self.btn_start)
        controls.addWidget(self.btn_pause)
        controls.addWidget(self.btn_stop)
        layout.addLayout(controls)

    def update_status(self, status: str):
        if status == 'running':
            self.lbl_status.setText("● <b>EXECUTANDO</b>")
            self.lbl_status.setStyleSheet("color: #a6e3a1; font-size: 12px;")
            self.btn_start.setEnabled(False)
            self.btn_pause.setEnabled(True)
            self.btn_pause.setText("Pausar")
            self.btn_stop.setEnabled(True)
        elif status == 'paused':
            self.lbl_status.setText("● <b>PAUSADO</b>")
            self.lbl_status.setStyleSheet("color: #f9e2af; font-size: 12px;")
            self.btn_start.setEnabled(False)
            self.btn_pause.setEnabled(True)
            self.btn_pause.setText("Retomar")
            self.btn_stop.setEnabled(True)
        else:
            self.lbl_status.setText("● <b>PARADO</b>")
            self.lbl_status.setStyleSheet("color: #f38ba8; font-size: 12px;")
            self.btn_start.setEnabled(True)
            self.btn_pause.setEnabled(False)
            self.btn_pause.setText("Pausar")
            self.btn_stop.setEnabled(False)

    def update_stats(self, actions: int, cycles: int, elapsed: float):
        mins, secs = divmod(int(elapsed), 60)
        cps = (actions / elapsed) if elapsed > 0.05 else 0.0
        self.lbl_stats.setText(f"Ações: {actions} | Ciclos: {cycles} | {mins:02d}:{secs:02d} | {cps:.1f}/s")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        event.accept()
