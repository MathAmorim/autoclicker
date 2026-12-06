from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QComboBox, QRadioButton, QSpinBox, QPushButton, QButtonGroup, QListView
)
from PyQt6.QtCore import Qt, pyqtSignal
from .overlay import ScreenOverlay

class MousePanel(QWidget):
    """Panel containing mouse automation configurations."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # 1. Action configurations
        action_group = QGroupBox("Ação do Clique", self)
        action_layout = QHBoxLayout(action_group)
        action_layout.setContentsMargins(15, 20, 15, 15)
        action_layout.setSpacing(15)

        # Mouse Button Selector
        btn_label = QLabel("Botão do Mouse:", self)
        self.combo_button = QComboBox(self)
        self.combo_button.setView(QListView())
        self.combo_button.addItems(["Clique Esquerdo", "Clique Direito", "Clique do Meio", "Botão Extra 1 (X1)", "Botão Extra 2 (X2)"])
        
        # Action Type Selector
        type_label = QLabel("Tipo de Ação:", self)
        self.combo_type = QComboBox(self)
        self.combo_type.setView(QListView())
        self.combo_type.addItems(["Clique Simples", "Duplo Clique", "Pressionar e Segurar", "Soltar Botão"])

        action_layout.addWidget(btn_label)
        action_layout.addWidget(self.combo_button, 1)
        action_layout.addWidget(type_label)
        action_layout.addWidget(self.combo_type, 1)

        # 2. Location configurations
        location_group = QGroupBox("Localização do Clique", self)
        location_layout = QVBoxLayout(location_group)
        location_layout.setContentsMargins(15, 20, 15, 15)
        location_layout.setSpacing(10)

        # Current cursor radio
        self.radio_current = QRadioButton("Clique na posição atual do cursor", self)
        self.radio_current.setChecked(True)
        
        # Manual position radio
        self.radio_fixed = QRadioButton("Clique em coordenadas definidas manualmente:", self)

        # Button group to manage exclusive selection
        self.loc_button_group = QButtonGroup(self)
        self.loc_button_group.addButton(self.radio_current)
        self.loc_button_group.addButton(self.radio_fixed)

        # Coordinates inputs and Capture Button
        coords_layout = QHBoxLayout()
        coords_layout.setContentsMargins(20, 0, 0, 0)
        coords_layout.setSpacing(10)

        self.lbl_x = QLabel("X:", self)
        self.spin_x = QSpinBox(self)
        self.spin_x.setRange(-99999, 99999)
        self.spin_x.setEnabled(False)

        self.lbl_y = QLabel("Y:", self)
        self.spin_y = QSpinBox(self)
        self.spin_y.setRange(-99999, 99999)
        self.spin_y.setEnabled(False)

        self.btn_capture = QPushButton("Capturar Coordenadas", self)
        self.btn_capture.setEnabled(False)
        self.btn_capture.setToolTip("Corta a tela temporariamente para capturar coordenadas de clique.")

        coords_layout.addWidget(self.lbl_x)
        coords_layout.addWidget(self.spin_x, 1)
        coords_layout.addWidget(self.lbl_y)
        coords_layout.addWidget(self.spin_y, 1)
        coords_layout.addWidget(self.btn_capture)

        location_layout.addWidget(self.radio_current)
        location_layout.addWidget(self.radio_fixed)
        location_layout.addLayout(coords_layout)

        # Add groups to main layout
        layout.addWidget(action_group)
        layout.addWidget(location_group)
        layout.addStretch()

        # Connect signals
        self.radio_fixed.toggled.connect(self._toggle_coords_inputs)
        self.btn_capture.clicked.connect(self._open_overlay)

    def _toggle_coords_inputs(self, checked):
        """Enables or disables coordinates controls depending on selection."""
        self.spin_x.setEnabled(checked)
        self.spin_y.setEnabled(checked)
        self.btn_capture.setEnabled(checked)

    def _open_overlay(self):
        """Launches the overlay to capture coordinates on the selected screen."""
        from PyQt6.QtWidgets import QApplication
        
        self._close_all_overlays()
        self.overlays = []
        
        monitor_idx = "all"
        if hasattr(self, 'main_window') and self.main_window and hasattr(self.main_window, 'combo_monitor'):
            monitor_idx = self.main_window.combo_monitor.currentData()
            
        screens = QApplication.screens()
        for i, screen in enumerate(screens):
            if monitor_idx != "all" and monitor_idx != i:
                continue
            overlay = ScreenOverlay(screen)
            overlay.coords_selected.connect(self._on_coords_captured)
            overlay.cancelled.connect(self._close_all_overlays)
            self.overlays.append(overlay)
            overlay.show()

    def _on_coords_captured(self, x, y):
        self.spin_x.setValue(x)
        self.spin_y.setValue(y)
        self._close_all_overlays()

    def _close_all_overlays(self):
        if hasattr(self, 'overlays') and self.overlays:
            for overlay in self.overlays:
                overlay.close()
            self.overlays.clear()


    def get_config(self) -> dict:
        """Returns the configuration parsed for the executor."""
        btn_map = {
            0: 'left',
            1: 'right',
            2: 'middle',
            3: 'x1',
            4: 'x2'
        }
        act_map = {
            0: 'click',
            1: 'double_click',
            2: 'press',
            3: 'release'
        }
        
        button = btn_map[self.combo_button.currentIndex()]
        action = act_map[self.combo_type.currentIndex()]
        location_type = 'fixed' if self.radio_fixed.isChecked() else 'current'
        coords = (self.spin_x.value(), self.spin_y.value())

        return {
            'button': button,
            'action': action,
            'location_type': location_type,
            'coords': coords
        }

    def set_config(self, config: dict):
        """Loads configuration from profile dictionary."""
        button = config.get('button', 'left')
        action = config.get('action', 'click')
        location_type = config.get('location_type', 'current')
        coords = config.get('coords', (0, 0))

        # Map back to indices
        btn_rev_map = {'left': 0, 'right': 1, 'middle': 2, 'x1': 3, 'x2': 4}
        act_rev_map = {'click': 0, 'double_click': 1, 'press': 2, 'release': 3}

        self.combo_button.setCurrentIndex(btn_rev_map.get(button, 0))
        self.combo_type.setCurrentIndex(act_rev_map.get(action, 0))
        
        if location_type == 'fixed':
            self.radio_fixed.setChecked(True)
        else:
            self.radio_current.setChecked(True)

        self.spin_x.setValue(coords[0])
        self.spin_y.setValue(coords[1])
