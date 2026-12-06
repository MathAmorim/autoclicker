from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QCheckBox, QSpinBox, QComboBox, QPushButton, QListView, QScrollArea
)
from PyQt6.QtCore import Qt, QTimer
from core.window_utils import list_open_windows, get_pixel_rgb
from .overlay import ScreenOverlay


class HumanizationPanel(QWidget):
    """Panel for anti-detection humanization, target application binding, and pixel color triggers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self._pixel_rgb = (255, 255, 255)
        self.overlays = []
        self.init_ui()

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        content = QWidget(scroll)
        scroll.setWidget(content)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # 1. Anti-Detection Humanization Group
        hum_group = QGroupBox("Humanização (Anti-Detecção)", self)
        hum_layout = QVBoxLayout(hum_group)
        hum_layout.setContentsMargins(12, 18, 12, 10)
        hum_layout.setSpacing(8)

        # Coordinate Jitter
        row_jitter = QHBoxLayout()
        self.chk_jitter = QCheckBox("Dispersão de Coordenadas (Jitter):", self)
        self.spin_jitter_radius = QSpinBox(self)
        self.spin_jitter_radius.setRange(1, 200)
        self.spin_jitter_radius.setValue(5)
        self.spin_jitter_radius.setPrefix("± ")
        self.spin_jitter_radius.setSuffix(" px")
        self.spin_jitter_radius.setEnabled(False)
        row_jitter.addWidget(self.chk_jitter)
        row_jitter.addWidget(self.spin_jitter_radius)
        row_jitter.addStretch()
        hum_layout.addLayout(row_jitter)

        # Smooth Cursor Movement
        row_smooth = QHBoxLayout()
        self.chk_smooth_move = QCheckBox("Movimento Suave do Cursor (Curva):", self)
        self.spin_smooth_ms = QSpinBox(self)
        self.spin_smooth_ms.setRange(20, 1000)
        self.spin_smooth_ms.setValue(120)
        self.spin_smooth_ms.setSuffix(" ms")
        self.spin_smooth_ms.setEnabled(False)
        row_smooth.addWidget(self.chk_smooth_move)
        row_smooth.addWidget(self.spin_smooth_ms)
        row_smooth.addStretch()
        hum_layout.addLayout(row_smooth)

        # Random Hold Time
        row_hold = QHBoxLayout()
        self.chk_hold_time = QCheckBox("Duração Aleatória (Clique/Tecla):", self)
        self.spin_hold_min = QSpinBox(self)
        self.spin_hold_min.setRange(5, 500)
        self.spin_hold_min.setValue(35)
        self.spin_hold_min.setSuffix(" ms")
        self.spin_hold_min.setEnabled(False)

        self.spin_hold_max = QSpinBox(self)
        self.spin_hold_max.setRange(5, 1000)
        self.spin_hold_max.setValue(95)
        self.spin_hold_max.setSuffix(" ms")
        self.spin_hold_max.setEnabled(False)

        row_hold.addWidget(self.chk_hold_time)
        row_hold.addWidget(QLabel("Mín:", self))
        row_hold.addWidget(self.spin_hold_min)
        row_hold.addWidget(QLabel("Máx:", self))
        row_hold.addWidget(self.spin_hold_max)
        row_hold.addStretch()
        hum_layout.addLayout(row_hold)

        # Delay Jitter (%)
        row_delay = QHBoxLayout()
        self.chk_delay_jitter = QCheckBox("Variação Aleatória nos Atrasos:", self)
        self.spin_delay_jitter_pct = QSpinBox(self)
        self.spin_delay_jitter_pct.setRange(1, 50)
        self.spin_delay_jitter_pct.setValue(15)
        self.spin_delay_jitter_pct.setPrefix("± ")
        self.spin_delay_jitter_pct.setSuffix(" %")
        self.spin_delay_jitter_pct.setEnabled(False)
        row_delay.addWidget(self.chk_delay_jitter)
        row_delay.addWidget(self.spin_delay_jitter_pct)
        row_delay.addStretch()
        hum_layout.addLayout(row_delay)

        layout.addWidget(hum_group)

        # 2. Target Application Binding Group
        app_group = QGroupBox("Vínculo com Aplicativo Alvo (Perfil por App)", self)
        app_layout = QVBoxLayout(app_group)
        app_layout.setContentsMargins(12, 18, 12, 10)
        app_layout.setSpacing(8)

        self.chk_target_app = QCheckBox("Executar somente quando o aplicativo alvo estiver em foco", self)
        app_layout.addWidget(self.chk_target_app)

        row_app = QHBoxLayout()
        self.combo_target_app = QComboBox(self)
        self.combo_target_app.setEditable(True)
        self.combo_target_app.setView(QListView())
        self.combo_target_app.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        if self.combo_target_app.lineEdit():
            self.combo_target_app.lineEdit().setPlaceholderText("Ex: notepad.exe ou título da janela")
        self.combo_target_app.setEnabled(False)

        self.btn_refresh_apps = QPushButton("Atualizar", self)
        self.btn_refresh_apps.setEnabled(False)

        row_app.addWidget(QLabel("Aplicativo:", self))
        row_app.addWidget(self.combo_target_app, 1)
        row_app.addWidget(self.btn_refresh_apps)
        app_layout.addLayout(row_app)

        layout.addWidget(app_group)

        # 3. Visual Pixel Color Trigger Group
        pixel_group = QGroupBox("Gatilho Visual (Cor de Pixel)", self)
        pixel_layout = QVBoxLayout(pixel_group)
        pixel_layout.setContentsMargins(12, 18, 12, 10)
        pixel_layout.setSpacing(8)

        self.chk_pixel_trigger = QCheckBox("Ativar gatilho por cor de pixel", self)
        pixel_layout.addWidget(self.chk_pixel_trigger)

        row_px1 = QHBoxLayout()
        self.spin_pixel_x = QSpinBox(self)
        self.spin_pixel_x.setRange(-99999, 99999)
        self.spin_pixel_x.setEnabled(False)

        self.spin_pixel_y = QSpinBox(self)
        self.spin_pixel_y.setRange(-99999, 99999)
        self.spin_pixel_y.setEnabled(False)

        self.btn_pick_pixel = QPushButton("Capturar Pixel e Cor", self)
        self.btn_pick_pixel.setEnabled(False)

        self.lbl_color_swatch = QLabel(self)
        self.lbl_color_swatch.setFixedSize(22, 22)
        self.lbl_color_text = QLabel("#FFFFFF", self)
        self.lbl_color_text.setStyleSheet("color: #a6adc8; font-family: Consolas;")
        self._update_color_preview()

        row_px1.addWidget(QLabel("X:", self))
        row_px1.addWidget(self.spin_pixel_x)
        row_px1.addWidget(QLabel("Y:", self))
        row_px1.addWidget(self.spin_pixel_y)
        row_px1.addWidget(self.btn_pick_pixel)
        row_px1.addWidget(self.lbl_color_swatch)
        row_px1.addWidget(self.lbl_color_text)
        row_px1.addStretch()
        pixel_layout.addLayout(row_px1)

        row_px2 = QHBoxLayout()
        self.combo_pixel_mode = QComboBox(self)
        self.combo_pixel_mode.setView(QListView())
        self.combo_pixel_mode.addItems([
            "Executar quando a cor coincidir",
            "Executar quando a cor mudar"
        ])
        self.combo_pixel_mode.setEnabled(False)

        self.spin_pixel_tolerance = QSpinBox(self)
        self.spin_pixel_tolerance.setRange(0, 100)
        self.spin_pixel_tolerance.setValue(15)
        self.spin_pixel_tolerance.setPrefix("± ")
        self.spin_pixel_tolerance.setEnabled(False)

        row_px2.addWidget(QLabel("Condição:", self))
        row_px2.addWidget(self.combo_pixel_mode, 1)
        row_px2.addWidget(QLabel("Tolerância RGB:", self))
        row_px2.addWidget(self.spin_pixel_tolerance)
        pixel_layout.addLayout(row_px2)

        layout.addWidget(pixel_group)
        layout.addStretch()
        outer.addWidget(scroll)

        # Wire toggles
        self.chk_jitter.toggled.connect(self.spin_jitter_radius.setEnabled)
        self.chk_smooth_move.toggled.connect(self.spin_smooth_ms.setEnabled)
        self.chk_hold_time.toggled.connect(self._toggle_hold_inputs)
        self.chk_delay_jitter.toggled.connect(self.spin_delay_jitter_pct.setEnabled)
        self.chk_target_app.toggled.connect(self._toggle_app_inputs)
        self.chk_pixel_trigger.toggled.connect(self._toggle_pixel_inputs)

        self.btn_refresh_apps.clicked.connect(self.refresh_windows_list)
        self.btn_pick_pixel.clicked.connect(self._open_pixel_overlay)

        # Populate initial open windows list
        self.refresh_windows_list()

    def _toggle_hold_inputs(self, checked: bool):
        self.spin_hold_min.setEnabled(checked)
        self.spin_hold_max.setEnabled(checked)

    def _toggle_app_inputs(self, checked: bool):
        self.combo_target_app.setEnabled(checked)
        self.btn_refresh_apps.setEnabled(checked)

    def _toggle_pixel_inputs(self, checked: bool):
        self.spin_pixel_x.setEnabled(checked)
        self.spin_pixel_y.setEnabled(checked)
        self.btn_pick_pixel.setEnabled(checked)
        self.combo_pixel_mode.setEnabled(checked)
        self.spin_pixel_tolerance.setEnabled(checked)

    def refresh_windows_list(self):
        current_text = self.combo_target_app.currentText().strip()
        self.combo_target_app.clear()
        try:
            windows = list_open_windows()
        except Exception:
            windows = []

        for w in windows:
            label = f"{w['process_name']} — {w['title'][:45]}"
            self.combo_target_app.addItem(label, w['process_name'])

        if current_text:
            self.combo_target_app.setCurrentText(current_text)

    def _extract_target_app(self) -> str:
        text = self.combo_target_app.currentText().strip()
        idx = self.combo_target_app.currentIndex()
        if idx >= 0 and self.combo_target_app.itemText(idx) == text:
            data = self.combo_target_app.itemData(idx)
            if data:
                return str(data)
        if " — " in text:
            return text.split(" — ", 1)[0].strip()
        return text

    def _update_color_preview(self):
        r, g, b = self._pixel_rgb
        hex_color = f"#{r:02X}{g:02X}{b:02X}"
        self.lbl_color_swatch.setStyleSheet(
            f"background-color: {hex_color}; border: 1px solid #cdd6f4; border-radius: 3px;"
        )
        self.lbl_color_text.setText(f"{hex_color} ({r},{g},{b})")

    def _open_pixel_overlay(self):
        from PyQt6.QtWidgets import QApplication

        self._close_all_overlays()
        monitor_idx = "all"
        if self.main_window and hasattr(self.main_window, 'combo_monitor'):
            monitor_idx = self.main_window.combo_monitor.currentData()

        for i, screen in enumerate(QApplication.screens()):
            if monitor_idx != "all" and monitor_idx != i:
                continue
            overlay = ScreenOverlay(screen)
            overlay.coords_selected.connect(self._on_pixel_picked)
            overlay.cancelled.connect(self._close_all_overlays)
            self.overlays.append(overlay)
            overlay.show()

    def _on_pixel_picked(self, x: int, y: int):
        self.spin_pixel_x.setValue(x)
        self.spin_pixel_y.setValue(y)
        self._close_all_overlays()
        # Wait briefly so the translucent overlay is fully dismissed before sampling the true screen pixel
        QTimer.singleShot(80, lambda: self._sample_pixel_color(x, y))

    def _sample_pixel_color(self, x: int, y: int):
        try:
            self._pixel_rgb = get_pixel_rgb(x, y)
            self._update_color_preview()
        except Exception:
            pass

    def _close_all_overlays(self):
        if self.overlays:
            for overlay in self.overlays:
                overlay.close()
            self.overlays.clear()

    def get_config(self) -> dict:
        return {
            'jitter_enabled': self.chk_jitter.isChecked(),
            'jitter_radius': self.spin_jitter_radius.value(),
            'smooth_move_enabled': self.chk_smooth_move.isChecked(),
            'smooth_move_ms': self.spin_smooth_ms.value(),
            'hold_time_enabled': self.chk_hold_time.isChecked(),
            'hold_min_ms': self.spin_hold_min.value(),
            'hold_max_ms': max(self.spin_hold_min.value(), self.spin_hold_max.value()),
            'delay_jitter_enabled': self.chk_delay_jitter.isChecked(),
            'delay_jitter_pct': self.spin_delay_jitter_pct.value(),
            'target_app_enabled': self.chk_target_app.isChecked(),
            'target_app': self._extract_target_app(),
            'pixel_trigger_enabled': self.chk_pixel_trigger.isChecked(),
            'pixel_x': self.spin_pixel_x.value(),
            'pixel_y': self.spin_pixel_y.value(),
            'pixel_rgb': list(self._pixel_rgb),
            'pixel_tolerance': self.spin_pixel_tolerance.value(),
            'pixel_mode': 'change' if self.combo_pixel_mode.currentIndex() == 1 else 'match',
        }

    def set_config(self, config: dict):
        self.chk_jitter.setChecked(bool(config.get('jitter_enabled', False)))
        self.spin_jitter_radius.setValue(int(config.get('jitter_radius', 5)))

        self.chk_smooth_move.setChecked(bool(config.get('smooth_move_enabled', False)))
        self.spin_smooth_ms.setValue(int(config.get('smooth_move_ms', 120)))

        self.chk_hold_time.setChecked(bool(config.get('hold_time_enabled', False)))
        self.spin_hold_min.setValue(int(config.get('hold_min_ms', 35)))
        self.spin_hold_max.setValue(int(config.get('hold_max_ms', 95)))

        self.chk_delay_jitter.setChecked(bool(config.get('delay_jitter_enabled', False)))
        self.spin_delay_jitter_pct.setValue(int(config.get('delay_jitter_pct', 15)))

        self.chk_target_app.setChecked(bool(config.get('target_app_enabled', False)))
        target_app = config.get('target_app', '')
        if target_app:
            idx = self.combo_target_app.findData(target_app)
            if idx != -1:
                self.combo_target_app.setCurrentIndex(idx)
            else:
                self.combo_target_app.setCurrentText(target_app)

        self.chk_pixel_trigger.setChecked(bool(config.get('pixel_trigger_enabled', False)))
        self.spin_pixel_x.setValue(int(config.get('pixel_x', 0)))
        self.spin_pixel_y.setValue(int(config.get('pixel_y', 0)))

        rgb = config.get('pixel_rgb', [255, 255, 255])
        if isinstance(rgb, (list, tuple)) and len(rgb) == 3:
            self._pixel_rgb = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
            self._update_color_preview()

        self.spin_pixel_tolerance.setValue(int(config.get('pixel_tolerance', 15)))
        self.combo_pixel_mode.setCurrentIndex(1 if config.get('pixel_mode') == 'change' else 0)
