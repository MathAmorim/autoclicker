from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QLineEdit, QCheckBox, QComboBox, QPushButton, QMessageBox, QListView
)
from core.hotkey_listener import parse_hotkey_string, resolve_hold_vk


class HotkeysDialog(QDialog):
    """Dialog for configuring global hotkeys and Hold-to-Click mode."""

    HOLD_PRESETS = [
        ("Botão Extra 1 (Mouse X1)", "mouse_x1"),
        ("Botão Extra 2 (Mouse X2)", "mouse_x2"),
        ("Botão do Meio (Mouse)", "mouse_middle"),
        ("F6", "f6"),
        ("F9", "f9"),
        ("Alt", "alt"),
        ("Shift", "shift"),
        ("Ctrl", "ctrl"),
        ("Caps Lock", "caps_lock"),
    ]

    def __init__(self, current_config: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configurar Atalhos e Hold-to-Click")
        self.setMinimumWidth(380)
        self._result_config = dict(current_config)
        self._init_ui(current_config)

    def _init_ui(self, cfg: dict):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # 1. Global hotkeys
        hk_group = QGroupBox("Atalhos Globais (ex: F6, Ctrl+F6, Alt+X)", self)
        hk_layout = QVBoxLayout(hk_group)
        hk_layout.setSpacing(8)

        self.edit_start = QLineEdit(cfg.get("start", "F6"), self)
        self.edit_pause = QLineEdit(cfg.get("pause", "F7"), self)
        self.edit_stop = QLineEdit(cfg.get("stop", "F8"), self)

        for label_text, widget in [
            ("Iniciar / Retomar:", self.edit_start),
            ("Pausar / Retomar:", self.edit_pause),
            ("Parar:", self.edit_stop),
        ]:
            row = QHBoxLayout()
            lbl = QLabel(label_text, self)
            lbl.setFixedWidth(120)
            row.addWidget(lbl)
            row.addWidget(widget, 1)
            hk_layout.addLayout(row)

        layout.addWidget(hk_group)

        # 2. Hold-to-Click mode
        hold_group = QGroupBox("Modo Segurar para Clicar (Hold-to-Click)", self)
        hold_layout = QVBoxLayout(hold_group)
        hold_layout.setSpacing(8)

        self.chk_hold_mode = QCheckBox("Ativar modo Hold-to-Click (executa somente enquanto segurar)", self)
        self.chk_hold_mode.setChecked(bool(cfg.get("hold_mode_enabled", False)))
        hold_layout.addWidget(self.chk_hold_mode)

        row_hold = QHBoxLayout()
        row_hold.addWidget(QLabel("Tecla / Botão Gatilho:", self))
        self.combo_hold_key = QComboBox(self)
        self.combo_hold_key.setEditable(True)
        self.combo_hold_key.setView(QListView())
        for label, key_id in self.HOLD_PRESETS:
            self.combo_hold_key.addItem(label, key_id)

        curr_hold_key = cfg.get("hold_key", "mouse_x1")
        idx = self.combo_hold_key.findData(curr_hold_key)
        if idx != -1:
            self.combo_hold_key.setCurrentIndex(idx)
        else:
            self.combo_hold_key.setCurrentText(curr_hold_key)

        self.combo_hold_key.setEnabled(self.chk_hold_mode.isChecked())
        self.chk_hold_mode.toggled.connect(self.combo_hold_key.setEnabled)

        row_hold.addWidget(self.combo_hold_key, 1)
        hold_layout.addLayout(row_hold)

        layout.addWidget(hold_group)

        # Buttons
        btn_row = QHBoxLayout()
        self.btn_defaults = QPushButton("Padrões (F6/F7/F8)", self)
        self.btn_cancel = QPushButton("Cancelar", self)
        self.btn_ok = QPushButton("Aplicar", self)

        self.btn_defaults.clicked.connect(self._reset_defaults)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_ok.clicked.connect(self._validate_and_accept)

        btn_row.addWidget(self.btn_defaults)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_ok)
        layout.addLayout(btn_row)

    def _reset_defaults(self):
        self.edit_start.setText("F6")
        self.edit_pause.setText("F7")
        self.edit_stop.setText("F8")
        self.chk_hold_mode.setChecked(False)
        self.combo_hold_key.setCurrentIndex(0)

    def _get_selected_hold_key(self) -> str:
        idx = self.combo_hold_key.currentIndex()
        txt = self.combo_hold_key.currentText().strip()
        if idx >= 0 and self.combo_hold_key.itemText(idx) == txt:
            data = self.combo_hold_key.itemData(idx)
            if data:
                return str(data)
        return txt.lower()

    def _validate_and_accept(self):
        start_s = self.edit_start.text().strip()
        pause_s = self.edit_pause.text().strip()
        stop_s = self.edit_stop.text().strip()

        try:
            parse_hotkey_string(start_s)
            parse_hotkey_string(pause_s)
            parse_hotkey_string(stop_s)
        except ValueError as e:
            QMessageBox.warning(self, "Atalho Inválido", str(e))
            return

        if len({start_s.lower(), pause_s.lower(), stop_s.lower()}) < 3:
            QMessageBox.warning(self, "Atalhos Duplicados", "Iniciar, Pausar e Parar devem usar atalhos diferentes.")
            return

        hold_enabled = self.chk_hold_mode.isChecked()
        hold_key = self._get_selected_hold_key()
        if hold_enabled:
            try:
                resolve_hold_vk(hold_key)
            except ValueError as e:
                QMessageBox.warning(self, "Tecla Hold Inválida", str(e))
                return

        self._result_config = {
            "start": start_s,
            "pause": pause_s,
            "stop": stop_s,
            "hold_mode_enabled": hold_enabled,
            "hold_key": hold_key,
        }
        self.accept()

    def get_config(self) -> dict:
        return dict(self._result_config)
