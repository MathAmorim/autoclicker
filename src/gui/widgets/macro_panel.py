import copy
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QLineEdit, QCheckBox, QComboBox, QSpinBox, QPushButton,
    QListWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QListView, QScrollArea, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from core.hotkey_listener import parse_hotkey_string, resolve_hold_vk
from .key_capture import KeyCaptureInput


class MacroPanel(QWidget):
    """Panel for creating, editing, and managing hotkey-triggered keyboard macros with anti-detection."""

    macros_changed = pyqtSignal()
    test_macro_requested = pyqtSignal(dict)

    HOTKEY_PRESETS = [
        "F1", "F2", "F3", "F4", "F5", "F9", "F10", "F11", "F12",
        "Alt+1", "Alt+2", "Ctrl+1", "Ctrl+2", "mouse_x1", "mouse_x2"
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._macros: list[dict] = []
        self._current_idx: int = -1
        self._loading_editor: bool = False
        self.init_ui()

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        content = QWidget(scroll)
        scroll.setWidget(content)

        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)

        # Top global enable toggle
        top_row = QHBoxLayout()
        self.chk_macros_enabled = QCheckBox("Ativar escuta global de Macros por Hotkey", self)
        self.chk_macros_enabled.setStyleSheet("font-weight: bold; color: #a6e3a1;")
        top_row.addWidget(self.chk_macros_enabled)
        top_row.addStretch()
        main_layout.addLayout(top_row)

        # Body: Left (List) + Right (Editor)
        body = QHBoxLayout()
        body.setSpacing(10)

        # Left column: Macro list
        list_group = QGroupBox("Macros Salvas", self)
        list_group.setFixedWidth(210)
        list_layout = QVBoxLayout(list_group)
        list_layout.setContentsMargins(8, 14, 8, 8)
        list_layout.setSpacing(6)

        self.list_macros = QListWidget(self)
        list_layout.addWidget(self.list_macros, 1)

        list_btns = QHBoxLayout()
        list_btns.setSpacing(4)
        self.btn_new_macro = QPushButton("Nova", self)
        self.btn_dup_macro = QPushButton("Duplicar", self)
        self.btn_del_macro = QPushButton("Excluir", self)
        for b in (self.btn_new_macro, self.btn_dup_macro, self.btn_del_macro):
            b.setStyleSheet("padding: 4px 6px;")
        list_btns.addWidget(self.btn_new_macro)
        list_btns.addWidget(self.btn_dup_macro)
        list_btns.addWidget(self.btn_del_macro)
        list_layout.addLayout(list_btns)

        body.addWidget(list_group)

        # Right column: Selected macro editor
        self.editor_group = QGroupBox("Editor de Macro", self)
        ed_layout = QVBoxLayout(self.editor_group)
        ed_layout.setContentsMargins(10, 14, 10, 8)
        ed_layout.setSpacing(8)

        # Row 1: Name + Enabled
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Nome:", self))
        self.edit_name = QLineEdit(self)
        self.edit_name.setPlaceholderText("Ex: Combo Skill 1")
        self.chk_macro_active = QCheckBox("Ativa", self)
        self.chk_macro_active.setChecked(True)
        row1.addWidget(self.edit_name, 1)
        row1.addWidget(self.chk_macro_active)
        ed_layout.addLayout(row1)

        # Row 2: Hotkey (press-to-capture) + Trigger Mode
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Hotkey:", self))
        self.hotkey_input = KeyCaptureInput(
            placeholder="Ex: F1, Alt+1, mouse_x1",
            allow_mouse_buttons=True,
            parent=self,
        )
        row2.addWidget(self.hotkey_input, 1)

        row2.addWidget(QLabel("Disparo:", self))
        self.combo_trigger_mode = QComboBox(self)
        self.combo_trigger_mode.setView(QListView())
        self.combo_trigger_mode.addItems(["Uma vez por acionamento", "Repetir enquanto segurar"])
        row2.addWidget(self.combo_trigger_mode, 1)
        ed_layout.addLayout(row2)

        # Row 3: Anti-Detection per macro
        ad_row = QHBoxLayout()
        self.chk_anti_detect = QCheckBox("Anti-Detecção:", self)
        self.spin_delay_jitter = QSpinBox(self)
        self.spin_delay_jitter.setRange(0, 50)
        self.spin_delay_jitter.setValue(15)
        self.spin_delay_jitter.setPrefix("Atraso ±")
        self.spin_delay_jitter.setSuffix("%")
        self.spin_delay_jitter.setEnabled(False)

        self.spin_hold_min = QSpinBox(self)
        self.spin_hold_min.setRange(5, 500)
        self.spin_hold_min.setValue(35)
        self.spin_hold_min.setPrefix("Hold ")
        self.spin_hold_min.setSuffix("ms")
        self.spin_hold_min.setEnabled(False)

        self.spin_hold_max = QSpinBox(self)
        self.spin_hold_max.setRange(5, 1000)
        self.spin_hold_max.setValue(95)
        self.spin_hold_max.setPrefix("a ")
        self.spin_hold_max.setSuffix("ms")
        self.spin_hold_max.setEnabled(False)

        ad_row.addWidget(self.chk_anti_detect)
        ad_row.addWidget(self.spin_delay_jitter)
        ad_row.addWidget(self.spin_hold_min)
        ad_row.addWidget(self.spin_hold_max)
        ad_row.addStretch()
        ed_layout.addLayout(ad_row)

        # Steps Table
        self.table_steps = QTableWidget(self)
        self.table_steps.setColumnCount(3)
        self.table_steps.setHorizontalHeaderLabels(["Tecla / Combinação", "Atraso", "Unidade"])
        self.table_steps.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_steps.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_steps.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table_steps.setMinimumHeight(140)
        ed_layout.addWidget(self.table_steps, 1)

        # Add step row (with press-to-capture key input)
        add_row = QHBoxLayout()
        self.edit_step_key = KeyCaptureInput(
            placeholder="Ex: q, ctrl+e, space, enter",
            allow_mouse_buttons=False,
            parent=self,
        )

        self.spin_step_delay = QSpinBox(self)
        self.spin_step_delay.setRange(0, 3600000)
        self.spin_step_delay.setValue(100)

        self.combo_step_unit = QComboBox(self)
        self.combo_step_unit.setView(QListView())
        self.combo_step_unit.addItems(["ms", "s", "min"])

        self.btn_add_step = QPushButton("Adicionar Tecla", self)

        add_row.addWidget(self.edit_step_key, 2)
        add_row.addWidget(self.spin_step_delay, 1)
        add_row.addWidget(self.combo_step_unit)
        add_row.addWidget(self.btn_add_step)
        ed_layout.addLayout(add_row)

        # Step management + Apply/Test buttons
        act_row = QHBoxLayout()
        self.btn_step_up = QPushButton("Subir", self)
        self.btn_step_down = QPushButton("Descer", self)
        self.btn_step_remove = QPushButton("Remover", self)
        self.btn_step_clear = QPushButton("Limpar", self)
        self.btn_apply_macro = QPushButton("Salvar Macro", self)
        self.btn_apply_macro.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold;")
        self.btn_test_macro = QPushButton("Testar", self)

        act_row.addWidget(self.btn_step_up)
        act_row.addWidget(self.btn_step_down)
        act_row.addWidget(self.btn_step_remove)
        act_row.addWidget(self.btn_step_clear)
        act_row.addStretch()
        act_row.addWidget(self.btn_test_macro)
        act_row.addWidget(self.btn_apply_macro)
        ed_layout.addLayout(act_row)

        body.addWidget(self.editor_group, 1)
        main_layout.addLayout(body, 1)
        outer.addWidget(scroll)

        # Connect signals
        self.chk_macros_enabled.toggled.connect(lambda _: self.macros_changed.emit())
        self.chk_anti_detect.toggled.connect(self._toggle_anti_detect_inputs)

        self.list_macros.currentRowChanged.connect(self._on_macro_selected)
        self.btn_new_macro.clicked.connect(self._create_macro)
        self.btn_dup_macro.clicked.connect(self._duplicate_macro)
        self.btn_del_macro.clicked.connect(self._delete_macro)

        self.btn_add_step.clicked.connect(self._add_step)
        self.btn_step_up.clicked.connect(self._move_step_up)
        self.btn_step_down.clicked.connect(self._move_step_down)
        self.btn_step_remove.clicked.connect(self._remove_step)
        self.btn_step_clear.clicked.connect(self._clear_steps)
        self.btn_apply_macro.clicked.connect(self._apply_current_editor)
        self.btn_test_macro.clicked.connect(self._test_current_macro)

        self._set_editor_enabled(False)

    def _toggle_anti_detect_inputs(self, checked: bool):
        self.spin_delay_jitter.setEnabled(checked)
        self.spin_hold_min.setEnabled(checked)
        self.spin_hold_max.setEnabled(checked)

    def _set_editor_enabled(self, enabled: bool):
        self.editor_group.setEnabled(enabled)

    def _refresh_list(self, select_row: int = -1):
        self.list_macros.blockSignals(True)
        self.list_macros.clear()
        for m in self._macros:
            tag = "ON" if m.get("enabled", True) else "OFF"
            label = f"[{tag}] {m.get('name', 'Macro')} ({m.get('hotkey', '-')})"
            self.list_macros.addItem(label)
        self.list_macros.blockSignals(False)

        if 0 <= select_row < len(self._macros):
            self.list_macros.setCurrentRow(select_row)
            self._load_macro_into_editor(select_row)
        elif self._macros:
            self.list_macros.setCurrentRow(0)
            self._load_macro_into_editor(0)
        else:
            self._current_idx = -1
            self._set_editor_enabled(False)

    def _create_macro(self):
        idx = len(self._macros) + 1
        default_hk = self.HOTKEY_PRESETS[(idx - 1) % len(self.HOTKEY_PRESETS)]
        new_macro = {
            "name": f"Macro {idx}",
            "enabled": True,
            "hotkey": default_hk,
            "trigger_mode": "once",
            "anti_detect_enabled": True,
            "delay_jitter_pct": 15,
            "hold_min_ms": 35,
            "hold_max_ms": 95,
            "steps": [],
        }
        self._macros.append(new_macro)
        self._refresh_list(select_row=len(self._macros) - 1)
        self.macros_changed.emit()

    def _duplicate_macro(self):
        if 0 <= self._current_idx < len(self._macros):
            cloned = copy.deepcopy(self._macros[self._current_idx])
            cloned["name"] = f"{cloned.get('name', 'Macro')} (Cópia)"
            self._macros.append(cloned)
            self._refresh_list(select_row=len(self._macros) - 1)
            self.macros_changed.emit()

    def _delete_macro(self):
        if 0 <= self._current_idx < len(self._macros):
            self._macros.pop(self._current_idx)
            next_row = min(self._current_idx, len(self._macros) - 1)
            self._refresh_list(select_row=next_row)
            self.macros_changed.emit()

    def _on_macro_selected(self, row: int):
        if 0 <= row < len(self._macros):
            self._load_macro_into_editor(row)
        else:
            self._current_idx = -1
            self._set_editor_enabled(False)

    def _load_macro_into_editor(self, row: int):
        self._loading_editor = True
        self._current_idx = row
        self._set_editor_enabled(True)
        m = self._macros[row]

        self.edit_name.setText(m.get("name", ""))
        self.chk_macro_active.setChecked(bool(m.get("enabled", True)))
        self.hotkey_input.setText(m.get("hotkey", "F1"))
        self.combo_trigger_mode.setCurrentIndex(1 if m.get("trigger_mode") == "hold" else 0)

        self.chk_anti_detect.setChecked(bool(m.get("anti_detect_enabled", False)))
        self.spin_delay_jitter.setValue(int(m.get("delay_jitter_pct", 15)))
        self.spin_hold_min.setValue(int(m.get("hold_min_ms", 35)))
        self.spin_hold_max.setValue(int(m.get("hold_max_ms", 95)))

        self.table_steps.setRowCount(0)
        for st in m.get("steps", []):
            self._append_step_row(st.get("key", ""), int(st.get("delay", 100)), st.get("unit", "ms"))

        self._loading_editor = False

    def _append_step_row(self, key: str, delay: int, unit: str):
        r = self.table_steps.rowCount()
        self.table_steps.insertRow(r)

        item_key = QTableWidgetItem(key)
        item_delay = QTableWidgetItem(str(delay))
        self.table_steps.setItem(r, 0, item_key)
        self.table_steps.setItem(r, 1, item_delay)

        combo_u = QComboBox()
        combo_u.setView(QListView())
        combo_u.addItems(["ms", "s", "min"])
        combo_u.setCurrentText(unit if unit in ("ms", "s", "min") else "ms")
        self.table_steps.setCellWidget(r, 2, combo_u)

    def _add_step(self):
        key = self.edit_step_key.text().strip()
        if not key:
            return
        self._append_step_row(key, self.spin_step_delay.value(), self.combo_step_unit.currentText())
        self.edit_step_key.clear()
        self.edit_step_key.setFocus()

    def _remove_step(self):
        r = self.table_steps.currentRow()
        if r >= 0:
            self.table_steps.removeRow(r)

    def _clear_steps(self):
        self.table_steps.setRowCount(0)

    def _swap_step_rows(self, r1: int, r2: int):
        for col in (0, 1):
            i1 = self.table_steps.takeItem(r1, col)
            i2 = self.table_steps.takeItem(r2, col)
            self.table_steps.setItem(r1, col, i2)
            self.table_steps.setItem(r2, col, i1)

        c1 = self.table_steps.cellWidget(r1, 2)
        c2 = self.table_steps.cellWidget(r2, 2)
        u1 = c1.currentText() if c1 else "ms"
        u2 = c2.currentText() if c2 else "ms"

        nc1 = QComboBox()
        nc1.setView(QListView())
        nc1.addItems(["ms", "s", "min"])
        nc1.setCurrentText(u2)

        nc2 = QComboBox()
        nc2.setView(QListView())
        nc2.addItems(["ms", "s", "min"])
        nc2.setCurrentText(u1)

        self.table_steps.setCellWidget(r1, 2, nc1)
        self.table_steps.setCellWidget(r2, 2, nc2)

    def _move_step_up(self):
        r = self.table_steps.currentRow()
        if r > 0:
            self._swap_step_rows(r, r - 1)
            self.table_steps.setCurrentCell(r - 1, 0)

    def _move_step_down(self):
        r = self.table_steps.currentRow()
        if 0 <= r < self.table_steps.rowCount() - 1:
            self._swap_step_rows(r, r + 1)
            self.table_steps.setCurrentCell(r + 1, 0)

    def _collect_editor_macro(self) -> dict | None:
        name = self.edit_name.text().strip() or f"Macro {self._current_idx + 1}"
        hotkey = self.hotkey_input.text().strip()
        try:
            # Accept either standard hotkey or mouse extra button
            if hotkey.lower() in ("mouse_x1", "mouse_x2", "mouse_middle"):
                resolve_hold_vk(hotkey)
            else:
                parse_hotkey_string(hotkey)
        except ValueError as e:
            QMessageBox.warning(self, "Hotkey Inválida", str(e))
            return None

        steps = []
        for r in range(self.table_steps.rowCount()):
            key_item = self.table_steps.item(r, 0)
            delay_item = self.table_steps.item(r, 1)
            key_txt = key_item.text().strip() if key_item else ""
            if not key_txt:
                continue
            try:
                delay_val = max(0, int(delay_item.text().strip())) if delay_item else 100
            except ValueError:
                delay_val = 100
            combo_u = self.table_steps.cellWidget(r, 2)
            unit_txt = combo_u.currentText() if combo_u else "ms"
            steps.append({"key": key_txt, "delay": delay_val, "unit": unit_txt})

        hold_min = self.spin_hold_min.value()
        hold_max = max(hold_min, self.spin_hold_max.value())

        return {
            "name": name,
            "enabled": self.chk_macro_active.isChecked(),
            "hotkey": hotkey,
            "trigger_mode": "hold" if self.combo_trigger_mode.currentIndex() == 1 else "once",
            "anti_detect_enabled": self.chk_anti_detect.isChecked(),
            "delay_jitter_pct": self.spin_delay_jitter.value(),
            "hold_min_ms": hold_min,
            "hold_max_ms": hold_max,
            "steps": steps,
        }

    def _apply_current_editor(self):
        if not (0 <= self._current_idx < len(self._macros)):
            return
        updated = self._collect_editor_macro()
        if updated is None:
            return
        self._macros[self._current_idx] = updated
        self._refresh_list(select_row=self._current_idx)
        self.macros_changed.emit()

    def _test_current_macro(self):
        if not (0 <= self._current_idx < len(self._macros)):
            return
        updated = self._collect_editor_macro()
        if updated is None:
            return
        self._macros[self._current_idx] = updated
        self.test_macro_requested.emit(copy.deepcopy(updated))

    def get_config(self) -> dict:
        return {
            "enabled": self.chk_macros_enabled.isChecked(),
            "macros": copy.deepcopy(self._macros),
        }

    def set_config(self, config: dict):
        self.chk_macros_enabled.blockSignals(True)
        self.chk_macros_enabled.setChecked(bool(config.get("enabled", False)))
        self.chk_macros_enabled.blockSignals(False)

        self._macros = copy.deepcopy(config.get("macros", []))
        self._refresh_list(select_row=0 if self._macros else -1)
        self.macros_changed.emit()
