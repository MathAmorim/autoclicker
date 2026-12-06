from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QComboBox, QSpinBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QListView, QLineEdit,
    QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from .overlay import ScreenOverlay
from .points_overlay import PointsOverlayManager

class PointsPanel(QWidget):
    """Panel containing multiple click points automation configurations."""

    points_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self.points_overlay = PointsOverlayManager()
        self.init_ui()

    def init_ui(self):
        # Main layout containing only the scroll area
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)

        # Content widget for scroll area
        scroll_content = QWidget(scroll_area)
        scroll_area.setWidget(scroll_content)

        # Inner layout of the scroll content
        layout = QVBoxLayout(scroll_content)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(8)

        # 1. Config Group
        points_group = QGroupBox("Múltiplos Pontos de Clique", self)
        points_layout = QVBoxLayout(points_group)
        points_layout.setContentsMargins(10, 12, 10, 10)
        points_layout.setSpacing(6)

        # Table for points
        self.table_points = QTableWidget(self)
        self.table_points.setColumnCount(7)
        self.table_points.setHorizontalHeaderLabels(["Nome", "X", "Y", "Botão", "Ação", "Atraso", "Unidade"])
        self.table_points.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_points.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_points.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table_points.setFixedHeight(140)
        points_layout.addWidget(self.table_points)

        # Inputs Layout - Row 1 (Name, Coordinate Pick, Button, Action)
        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(6)

        # Name Input
        self.txt_name = QLineEdit(self)
        self.txt_name.setPlaceholderText("Nome (opcional)")

        self.btn_pick = QPushButton("Capturar Ponto", self)
        self.btn_pick.setToolTip("Selecionar um ponto na tela usando o cursor.")
        
        self.combo_btn = QComboBox(self)
        self.combo_btn.setView(QListView())
        self.combo_btn.addItems(["Esquerdo", "Direito", "Meio"])

        self.combo_act = QComboBox(self)
        self.combo_act.setView(QListView())
        self.combo_act.addItems(["Clique", "Duplo Clique"])

        row1_layout.addWidget(self.txt_name, 1)
        row1_layout.addWidget(self.btn_pick, 1)
        row1_layout.addWidget(self.combo_btn, 1)
        row1_layout.addWidget(self.combo_act, 1)
        points_layout.addLayout(row1_layout)

        # Inputs Layout - Row 2 (Delay Value, Delay Unit, Coordinates status, Add button)
        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(6)

        lbl_delay = QLabel("Atraso:", self)
        self.spin_delay = QSpinBox(self)
        self.spin_delay.setRange(1, 3600000)
        self.spin_delay.setValue(500)

        # Time Unit selector for this point
        self.combo_point_unit = QComboBox(self)
        self.combo_point_unit.setView(QListView())
        self.combo_point_unit.addItems(["ms", "s", "min"])

        # Coordinates status label
        self.picked_coords = (0, 0)
        self.lbl_current_coords = QLabel("Coord: (0, 0)", self)
        self.lbl_current_coords.setStyleSheet("color: #89b4fa; font-weight: bold;")

        self.btn_add = QPushButton("Adicionar Ponto", self)
        self.btn_add.setToolTip("Adiciona o ponto capturado ou configurado à lista.")

        row2_layout.addWidget(lbl_delay)
        row2_layout.addWidget(self.spin_delay, 1)
        row2_layout.addWidget(self.combo_point_unit, 1)
        row2_layout.addWidget(self.lbl_current_coords, 1)
        row2_layout.addWidget(self.btn_add, 2)
        points_layout.addLayout(row2_layout)

        # Row 3 (Management Buttons + Execution Mode Loop)
        row3_layout = QHBoxLayout()
        row3_layout.setSpacing(6)

        self.btn_up = QPushButton("Subir", self)
        self.btn_down = QPushButton("Descer", self)
        self.btn_remove = QPushButton("Remover", self)
        self.btn_clear = QPushButton("Limpar", self)

        self.btn_toggle_overlay = QPushButton("Mostrar Pontos", self)
        self.btn_toggle_overlay.setCheckable(True)
        self.btn_toggle_overlay.setToolTip("Exibe marcadores numerados translúcidos sobre a tela.")

        lbl_loop = QLabel("Loop:", self)
        self.combo_loop_mode = QComboBox(self)
        self.combo_loop_mode.setView(QListView())
        self.combo_loop_mode.addItems(["Contínuo", "Uma Vez"])

        row3_layout.addWidget(self.btn_up)
        row3_layout.addWidget(self.btn_down)
        row3_layout.addWidget(self.btn_remove)
        row3_layout.addWidget(self.btn_clear)
        row3_layout.addWidget(self.btn_toggle_overlay)
        row3_layout.addWidget(lbl_loop)
        row3_layout.addWidget(self.combo_loop_mode, 1)
        points_layout.addLayout(row3_layout)

        layout.addWidget(points_group)
        main_layout.addWidget(scroll_area)

        # Connect signals
        self.btn_pick.clicked.connect(self._open_overlay)
        self.btn_add.clicked.connect(self._add_point)
        self.btn_remove.clicked.connect(self._remove_point)
        self.btn_clear.clicked.connect(self._clear_points)
        self.btn_up.clicked.connect(self._move_up)
        self.btn_down.clicked.connect(self._move_down)
        self.btn_toggle_overlay.toggled.connect(self._on_toggle_points_overlay)
        self.points_changed.connect(self.refresh_points_overlay)

    def _open_overlay(self):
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
        self.picked_coords = (x, y)
        self.lbl_current_coords.setText(f"Coord: ({x}, {y})")
        self._close_all_overlays()

    def _close_all_overlays(self):
        if hasattr(self, 'overlays') and self.overlays:
            for overlay in self.overlays:
                overlay.close()
            self.overlays.clear()


    def _get_current_jitter_radius(self) -> int:
        if self.main_window and hasattr(self.main_window, 'humanization_panel'):
            hcfg = self.main_window.humanization_panel.get_config()
            if hcfg.get('jitter_enabled'):
                return int(hcfg.get('jitter_radius', 0))
        return 0

    def _on_toggle_points_overlay(self, checked: bool):
        if checked:
            self.btn_toggle_overlay.setText("Ocultar Pontos")
            self.points_overlay.show_points(
                self.get_config().get('points', []),
                jitter_radius=self._get_current_jitter_radius()
            )
        else:
            self.btn_toggle_overlay.setText("Mostrar Pontos")
            self.points_overlay.hide()

    def refresh_points_overlay(self):
        if self.points_overlay.is_visible():
            self.points_overlay.refresh(
                self.get_config().get('points', []),
                jitter_radius=self._get_current_jitter_radius()
            )

    def hide_overlay(self):
        if self.btn_toggle_overlay.isChecked():
            self.btn_toggle_overlay.setChecked(False)
        else:
            self.points_overlay.hide()

    def _add_point(self):
        name_str = self.txt_name.text().strip()
        if not name_str:
            name_str = "-"
        x, y = self.picked_coords
        button_str = self.combo_btn.currentText()
        action_str = self.combo_act.currentText()
        delay_val = self.spin_delay.value()
        unit_str = self.combo_point_unit.currentText()

        row = self.table_points.rowCount()
        self.table_points.insertRow(row)

        item_name = QTableWidgetItem(name_str)
        item_x = QTableWidgetItem(str(x))
        item_y = QTableWidgetItem(str(y))
        item_btn = QTableWidgetItem(button_str)
        item_act = QTableWidgetItem(action_str)
        item_delay = QTableWidgetItem(str(delay_val))

        # Disable cell editing for coordinates, button, and action, but keep Name and Delay editable
        for item in [item_x, item_y, item_btn, item_act]:
            item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)

        item_name.setFlags(item_name.flags() | Qt.ItemFlag.ItemIsEditable)
        item_delay.setFlags(item_delay.flags() | Qt.ItemFlag.ItemIsEditable)

        self.table_points.setItem(row, 0, item_name)
        self.table_points.setItem(row, 1, item_x)
        self.table_points.setItem(row, 2, item_y)
        self.table_points.setItem(row, 3, item_btn)
        self.table_points.setItem(row, 4, item_act)
        self.table_points.setItem(row, 5, item_delay)

        # Set ComboBox widget for the unit cell
        combo_unit = QComboBox()
        combo_unit.setView(QListView())
        combo_unit.addItems(["ms", "s", "min"])
        combo_unit.setCurrentText(unit_str)
        self.table_points.setCellWidget(row, 6, combo_unit)

        self.txt_name.clear()
        self.points_changed.emit()

    def _remove_point(self):
        curr_row = self.table_points.currentRow()
        if curr_row >= 0:
            self.table_points.removeRow(curr_row)
            self.points_changed.emit()

    def _clear_points(self):
        self.table_points.setRowCount(0)
        self.picked_coords = (0, 0)
        self.lbl_current_coords.setText("Coord: (0, 0)")
        self.points_changed.emit()

    def _move_up(self):
        row = self.table_points.currentRow()
        if row > 0:
            self._swap_rows(row, row - 1)
            self.table_points.setCurrentCell(row - 1, 0)
            self.points_changed.emit()

    def _move_down(self):
        row = self.table_points.currentRow()
        if row >= 0 and row < self.table_points.rowCount() - 1:
            self._swap_rows(row, row + 1)
            self.table_points.setCurrentCell(row + 1, 0)
            self.points_changed.emit()

    def _swap_rows(self, row1, row2):
        for col in range(self.table_points.columnCount()):
            if col == 6:  # Unidade column uses cell widget QComboBox
                combo1 = self.table_points.cellWidget(row1, col)
                combo2 = self.table_points.cellWidget(row2, col)
                
                val1 = combo1.currentText() if combo1 else "ms"
                val2 = combo2.currentText() if combo2 else "ms"
                
                new_combo1 = QComboBox()
                new_combo1.setView(QListView())
                new_combo1.addItems(["ms", "s", "min"])
                new_combo1.setCurrentText(val2)
                
                new_combo2 = QComboBox()
                new_combo2.setView(QListView())
                new_combo2.addItems(["ms", "s", "min"])
                new_combo2.setCurrentText(val1)
                
                self.table_points.setCellWidget(row1, col, new_combo1)
                self.table_points.setCellWidget(row2, col, new_combo2)
            else:
                item1 = self.table_points.takeItem(row1, col)
                item2 = self.table_points.takeItem(row2, col)
                self.table_points.setItem(row1, col, item2)
                self.table_points.setItem(row2, col, item1)

    def get_config(self) -> dict:
        """Parses UI table data into executor point config dict."""
        points = []
        btn_map = {"Esquerdo": "left", "Direito": "right", "Meio": "middle"}
        act_map = {"Clique": "click", "Duplo Clique": "double_click"}

        for r in range(self.table_points.rowCount()):
            name = self.table_points.item(r, 0).text().strip()
            x = int(self.table_points.item(r, 1).text())
            y = int(self.table_points.item(r, 2).text())
            btn = btn_map[self.table_points.item(r, 3).text()]
            act = act_map[self.table_points.item(r, 4).text()]
            
            try:
                delay = int(self.table_points.item(r, 5).text())
            except ValueError:
                delay = 500
                self.table_points.item(r, 5).setText("500")
                
            combo_unit = self.table_points.cellWidget(r, 6)
            unit = combo_unit.currentText() if combo_unit else "ms"
            
            points.append({
                "name": name,
                "x": x,
                "y": y,
                "button": btn,
                "action": act,
                "delay": delay,
                "unit": unit
            })

        loop_mode = 'once' if self.combo_loop_mode.currentIndex() == 1 else 'sequential'

        return {
            'points': points,
            'loop_mode': loop_mode
        }

    def set_config(self, config: dict):
        """Loads points config into the UI."""
        self.table_points.setRowCount(0)
        points = config.get('points', [])
        
        btn_rev_map = {"left": "Esquerdo", "right": "Direito", "middle": "Meio"}
        act_rev_map = {"click": "Clique", "double_click": "Duplo Clique"}

        for pt in points:
            row = self.table_points.rowCount()
            self.table_points.insertRow(row)

            name = pt.get('name', '-')
            item_name = QTableWidgetItem(name)
            item_x = QTableWidgetItem(str(pt.get('x', 0)))
            item_y = QTableWidgetItem(str(pt.get('y', 0)))
            item_btn = QTableWidgetItem(btn_rev_map.get(pt.get('button', 'left'), "Esquerdo"))
            item_act = QTableWidgetItem(act_rev_map.get(pt.get('action', 'click'), "Clique"))
            item_delay = QTableWidgetItem(str(pt.get('delay', 500)))

            for item in [item_x, item_y, item_btn, item_act]:
                item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)

            item_name.setFlags(item_name.flags() | Qt.ItemFlag.ItemIsEditable)
            item_delay.setFlags(item_delay.flags() | Qt.ItemFlag.ItemIsEditable)

            self.table_points.setItem(row, 0, item_name)
            self.table_points.setItem(row, 1, item_x)
            self.table_points.setItem(row, 2, item_y)
            self.table_points.setItem(row, 3, item_btn)
            self.table_points.setItem(row, 4, item_act)
            self.table_points.setItem(row, 5, item_delay)

            combo_unit = QComboBox()
            combo_unit.setView(QListView())
            combo_unit.addItems(["ms", "s", "min"])
            combo_unit.setCurrentText(pt.get('unit', 'ms'))
            self.table_points.setCellWidget(row, 6, combo_unit)

        loop_mode = config.get('loop_mode', 'sequential')
        self.combo_loop_mode.setCurrentIndex(1 if loop_mode == 'once' else 0)
        self.points_changed.emit()
