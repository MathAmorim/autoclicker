from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QComboBox, QLineEdit, QSpinBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QListView
)
from PyQt6.QtCore import Qt

class KeyPanel(QWidget):
    """Panel containing keyboard automation configurations."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # 1. Main Action group
        main_group = QGroupBox("Modo Teclado", self)
        main_layout = QVBoxLayout(main_group)
        main_layout.setContentsMargins(15, 20, 15, 15)
        main_layout.setSpacing(10)

        # Action Type Selector
        type_layout = QHBoxLayout()
        type_lbl = QLabel("Tipo de Simulação:", self)
        self.combo_type = QComboBox(self)
        self.combo_type.setView(QListView())
        self.combo_type.addItems([
            "Pressionar Tecla(s) Simples",
            "Pressionar e Segurar",
            "Soltar Tecla(s)",
            "Combinação de Teclas",
            "Sequência Personalizada"
        ])
        type_layout.addWidget(type_lbl)
        type_layout.addWidget(self.combo_type, 1)
        main_layout.addLayout(type_layout)

        # Standard Key Input (shown for non-sequence modes)
        self.standard_input_widget = QWidget(self)
        standard_layout = QHBoxLayout(self.standard_input_widget)
        standard_layout.setContentsMargins(0, 0, 0, 0)
        standard_layout.setSpacing(10)

        self.key_lbl = QLabel("Tecla(s):", self)
        self.edit_keys = QLineEdit(self)
        self.edit_keys.setPlaceholderText("Ex: a, enter, space, ctrl, shift (separe com vírgulas)")
        self.edit_keys.setToolTip("Digite nomes das teclas. Para múltiplos, separe por vírgula.")

        standard_layout.addWidget(self.key_lbl)
        standard_layout.addWidget(self.edit_keys, 1)
        main_layout.addWidget(self.standard_input_widget)

        # 2. Sequence configuration (shown ONLY when Sequência is selected)
        self.sequence_widget = QWidget(self)
        sequence_layout = QVBoxLayout(self.sequence_widget)
        sequence_layout.setContentsMargins(0, 0, 0, 0)
        sequence_layout.setSpacing(10)

        seq_lbl = QLabel("Etapas da Sequência:", self)
        sequence_layout.addWidget(seq_lbl)

        # Table for sequence steps
        self.table_seq = QTableWidget(self)
        self.table_seq.setColumnCount(2)
        self.table_seq.setHorizontalHeaderLabels(["Tecla / Atalho", "Atraso (ms)"])
        self.table_seq.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_seq.verticalHeader().setVisible(True)
        self.table_seq.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_seq.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table_seq.setFixedHeight(150)
        sequence_layout.addWidget(self.table_seq)

        # Inputs to add steps
        add_step_layout = QHBoxLayout()
        self.edit_step_key = QLineEdit(self)
        self.edit_step_key.setPlaceholderText("Ex: ctrl+c, enter, a")
        
        self.spin_step_delay = QSpinBox(self)
        self.spin_step_delay.setRange(0, 3600000)
        self.spin_step_delay.setValue(500)
        self.spin_step_delay.setSuffix(" ms")

        self.btn_add_step = QPushButton("Adicionar Passo", self)
        
        add_step_layout.addWidget(self.edit_step_key, 2)
        add_step_layout.addWidget(self.spin_step_delay, 1)
        add_step_layout.addWidget(self.btn_add_step)
        sequence_layout.addLayout(add_step_layout)

        # Sequence actions
        actions_layout = QHBoxLayout()
        self.btn_remove_step = QPushButton("Remover Selecionado", self)
        self.btn_clear_seq = QPushButton("Limpar Tudo", self)
        actions_layout.addWidget(self.btn_remove_step)
        actions_layout.addWidget(self.btn_clear_seq)
        sequence_layout.addLayout(actions_layout)

        main_layout.addWidget(self.sequence_widget)
        self.sequence_widget.setVisible(False)  # Hide initially

        layout.addWidget(main_group)
        layout.addStretch()

        # Connect signals
        self.combo_type.currentIndexChanged.connect(self._on_type_changed)
        self.btn_add_step.clicked.connect(self._add_step)
        self.btn_remove_step.clicked.connect(self._remove_step)
        self.btn_clear_seq.clicked.connect(self._clear_steps)

    def _on_type_changed(self, index):
        """Shows/hides inputs depending on keyboard mode."""
        is_seq = (index == 4)  # "Sequência Personalizada"
        self.standard_input_widget.setVisible(not is_seq)
        self.sequence_widget.setVisible(is_seq)

    def _add_step(self):
        key = self.edit_step_key.text().strip()
        if not key:
            return
        
        delay = self.spin_step_delay.value()
        row = self.table_seq.rowCount()
        self.table_seq.insertRow(row)
        
        item_key = QTableWidgetItem(key)
        item_delay = QTableWidgetItem(str(delay))
        item_key.setFlags(item_key.flags() ^ Qt.ItemFlag.ItemIsEditable)
        item_delay.setFlags(item_delay.flags() ^ Qt.ItemFlag.ItemIsEditable)

        self.table_seq.setItem(row, 0, item_key)
        self.table_seq.setItem(row, 1, item_delay)
        
        self.edit_step_key.clear()
        self.edit_step_key.setFocus()

    def _remove_step(self):
        curr_row = self.table_seq.currentRow()
        if curr_row >= 0:
            self.table_seq.removeRow(curr_row)

    def _clear_steps(self):
        self.table_seq.setRowCount(0)

    def get_config(self) -> dict:
        """Parses UI state into executor configuration dict."""
        idx = self.combo_type.currentIndex()
        action_map = {
            0: 'tap',
            1: 'press',
            2: 'release',
            3: 'combination',
            4: 'sequence'
        }
        action_type = action_map[idx]

        if action_type == 'sequence':
            steps = []
            for r in range(self.table_seq.rowCount()):
                key = self.table_seq.item(r, 0).text()
                delay = int(self.table_seq.item(r, 1).text())
                steps.append({"key": key, "delay": delay})
            return {
                'action_type': 'sequence',
                'keys': steps
            }
        else:
            # Parse comma-separated list of keys
            raw_keys = self.edit_keys.text().split(',')
            keys_list = [k.strip() for k in raw_keys if k.strip()]
            
            # Handle combination mode keys mapping
            if action_type == 'combination' and keys_list:
                # If they typed ctrl+c in a single entry instead of separating by comma, split it
                if len(keys_list) == 1 and '+' in keys_list[0]:
                    keys_list = keys_list[0].split('+')
                    keys_list = [k.strip() for k in keys_list if k.strip()]
            
            return {
                'action_type': action_type,
                'keys': keys_list
            }

    def set_config(self, config: dict):
        """Loads keyboard configurations from a profile dict."""
        action_type = config.get('action_type', 'tap')
        keys = config.get('keys', [])

        action_rev_map = {
            'tap': 0,
            'press': 1,
            'release': 2,
            'combination': 3,
            'sequence': 4
        }
        idx = action_rev_map.get(action_type, 0)
        self.combo_type.setCurrentIndex(idx)

        if action_type == 'sequence':
            self.table_seq.setRowCount(0)
            for step in keys:
                row = self.table_seq.rowCount()
                self.table_seq.insertRow(row)
                
                item_key = QTableWidgetItem(step.get('key', ''))
                item_delay = QTableWidgetItem(str(step.get('delay', 500)))
                item_key.setFlags(item_key.flags() ^ Qt.ItemFlag.ItemIsEditable)
                item_delay.setFlags(item_delay.flags() ^ Qt.ItemFlag.ItemIsEditable)

                self.table_seq.setItem(row, 0, item_key)
                self.table_seq.setItem(row, 1, item_delay)
        else:
            # Join keys list with comma
            text = ", ".join(keys)
            self.edit_keys.setText(text)
