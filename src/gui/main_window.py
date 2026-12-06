import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QComboBox, QSpinBox, QPushButton, QTabWidget,
    QFileDialog, QMessageBox, QSplitter, QListView, QStyledItemDelegate,
    QGridLayout
)
from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtGui import QIcon

def get_asset_path(relative_path: str) -> str:
    """Returns the absolute path to an asset, handling PyInstaller packaging."""
    import sys
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(base_dir, relative_path)

from core.executor import AutoClickerExecutor
from core.hotkey_listener import GlobalHotkeyListener
from core.profile_manager import ProfileManager
from gui.widgets.mouse_panel import MousePanel
from gui.widgets.key_panel import KeyPanel
from gui.widgets.points_panel import PointsPanel
from gui.widgets.humanization_panel import HumanizationPanel
from gui.widgets.log_panel import LogPanel
from gui.styles import DARK_THEME_QSS

class MainWindow(QMainWindow):
    """Main window integrating all widgets, profiles, executors, and hotkey listeners."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AutoClicker Pro - Leve & Seguro")
        self.resize(850, 680)
        self.setMinimumSize(850, 650)
        self.setStyleSheet(DARK_THEME_QSS)

        # Set window icon
        icon_path = get_asset_path("icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # Core components
        self.executor = AutoClickerExecutor(self)
        self.hotkey_listener = GlobalHotkeyListener(self)
        self._last_exec_mode = 'mouse'

        self.init_ui()
        self.setup_hotkeys()
        
        # Connect executor logs to log panel
        self.executor.log_message.connect(self.log_panel.log)
        self.executor.status_changed.connect(self._on_executor_status_changed)

        self.log_panel.log('success', "Atalhos: F6 = Iniciar/Retomar | F7 = Pausar | F8 = Parar")

        # Auto-load default profile if it exists
        default_profile_path = os.path.join(os.getcwd(), "default_profile.json")
        if os.path.exists(default_profile_path):
            self.load_profile()

    def init_ui(self):
        # Main central widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        # Main layout (Split horizontal layout)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Left Panel (Execution controls & profiles)
        left_panel = QWidget(self)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # 1. Execution Group (Reduced margins and button heights)
        exec_group = QGroupBox("Controles", self)
        exec_layout = QVBoxLayout(exec_group)
        exec_layout.setContentsMargins(8, 12, 8, 8)
        exec_layout.setSpacing(6)

        self.btn_start = QPushButton("Iniciar (F6)", self)
        self.btn_start.setObjectName("btn_start")
        self.btn_start.setMinimumHeight(32)
        
        self.btn_pause = QPushButton("Pausar (F7)", self)
        self.btn_pause.setObjectName("btn_pause")
        self.btn_pause.setMinimumHeight(26)
        self.btn_pause.setEnabled(False)

        self.btn_stop = QPushButton("Parar (F8)", self)
        self.btn_stop.setObjectName("btn_stop")
        self.btn_stop.setMinimumHeight(32)
        self.btn_stop.setEnabled(False)

        self.lbl_status = QLabel("Status: <b>PARADO</b>", self)
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("font-size: 13px; color: #a6adc8; padding: 2px;")

        exec_layout.addWidget(self.btn_start)
        exec_layout.addWidget(self.btn_pause)
        exec_layout.addWidget(self.btn_stop)
        exec_layout.addWidget(self.lbl_status)
        left_layout.addWidget(exec_group)

        # 2. Profiles Group (Grid layout to save vertical space)
        profile_group = QGroupBox("Perfis", self)
        profile_layout = QGridLayout(profile_group)
        profile_layout.setContentsMargins(8, 12, 8, 8)
        profile_layout.setSpacing(6)

        self.btn_load_profile = QPushButton("Carregar", self)
        self.btn_save_profile = QPushButton("Salvar", self)
        self.btn_export_profile = QPushButton("Exportar", self)
        self.btn_import_profile = QPushButton("Importar", self)

        # Short height for buttons to be compact
        for btn in [self.btn_load_profile, self.btn_save_profile, self.btn_export_profile, self.btn_import_profile]:
            btn.setMinimumHeight(26)

        profile_layout.addWidget(self.btn_load_profile, 0, 0)
        profile_layout.addWidget(self.btn_save_profile, 0, 1)
        profile_layout.addWidget(self.btn_import_profile, 1, 0)
        profile_layout.addWidget(self.btn_export_profile, 1, 1)
        left_layout.addWidget(profile_group)

        # 3. Monitor Group
        monitor_group = QGroupBox("Monitor de Execução", self)
        monitor_layout = QVBoxLayout(monitor_group)
        monitor_layout.setContentsMargins(8, 12, 8, 8)
        monitor_layout.setSpacing(4)

        self.combo_monitor = QComboBox(self)
        self.combo_monitor.setView(QListView())
        self.combo_monitor.setItemDelegate(QStyledItemDelegate())
        
        # Populate monitors
        self.combo_monitor.addItem("Todos os Monitores", "all")
        from PyQt6.QtWidgets import QApplication
        screens = QApplication.screens()
        for i, screen in enumerate(screens):
            geom = screen.geometry()
            name = f"Monitor {i+1} ({geom.width()}x{geom.height()})"
            if screen == QApplication.primaryScreen():
                name += " [Principal]"
            self.combo_monitor.addItem(name, i)
        
        monitor_layout.addWidget(self.combo_monitor)
        left_layout.addWidget(monitor_group)

        # 4. Tips & Help Group
        tips_group = QGroupBox("Dicas e Ajuda", self)
        tips_layout = QVBoxLayout(tips_group)
        tips_layout.setContentsMargins(8, 12, 8, 8)
        tips_layout.setSpacing(6)

        self.combo_tips = QComboBox(self)
        self.combo_tips.setView(QListView())
        self.combo_tips.setItemDelegate(QStyledItemDelegate())
        self.combo_tips.addItems(["Mouse", "Teclado", "Múltiplos Pontos", "Humanização", "Atalhos Globais"])

        self.lbl_tip_desc = QLabel(self)
        self.lbl_tip_desc.setWordWrap(True)
        self.lbl_tip_desc.setStyleSheet("color: #a6adc8; font-size: 11px; line-height: 14px;")
        
        tips_layout.addWidget(self.combo_tips)
        tips_layout.addWidget(self.lbl_tip_desc)
        left_layout.addWidget(tips_group)

        # 5. Version Info
        version_group = QGroupBox("Sobre", self)
        version_layout = QVBoxLayout(version_group)
        version_layout.setContentsMargins(8, 10, 8, 10)
        
        lbl_version = QLabel("Versão: 1.3.0", self)
        lbl_version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_version.setStyleSheet("color: #a6adc8; font-weight: bold; font-size: 11px;")
        
        version_layout.addWidget(lbl_version)
        left_layout.addWidget(version_group)

        left_layout.addStretch()
        left_panel.setFixedWidth(180)
        main_layout.addWidget(left_panel)

        # Right Panel split (Top: Tabs & Settings, Bottom: Collapsible Log)
        self.right_splitter = QSplitter(Qt.Orientation.Vertical, self)
        
        # Right Top Container
        top_container = QWidget(self)
        top_layout = QVBoxLayout(top_container)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(10)

        # Global Time Settings Group
        time_group = QGroupBox("Configurações Globais de Tempo (Atraso)", self)
        time_outer_layout = QVBoxLayout(time_group)
        time_outer_layout.setContentsMargins(15, 20, 15, 10)
        time_outer_layout.setSpacing(8)

        time_layout = QHBoxLayout()
        time_layout.setSpacing(12)

        time_layout.addWidget(QLabel("Tipo de Intervalo:", self))
        self.combo_interval_type = QComboBox(self)
        self.combo_interval_type.setView(QListView())
        self.combo_interval_type.setItemDelegate(QStyledItemDelegate())
        self.combo_interval_type.addItems(["Fixo", "Aleatório (Faixa)"])
        time_layout.addWidget(self.combo_interval_type, 1)

        time_layout.addWidget(QLabel("Unidade:", self))
        self.combo_time_unit = QComboBox(self)
        self.combo_time_unit.setView(QListView())
        self.combo_time_unit.setItemDelegate(QStyledItemDelegate())
        self.combo_time_unit.addItems(["ms", "s", "min"])
        time_layout.addWidget(self.combo_time_unit, 1)

        # Sub-container for fixed interval
        self.fixed_widget = QWidget(self)
        fixed_lay = QHBoxLayout(self.fixed_widget)
        fixed_lay.setContentsMargins(0, 0, 0, 0)
        self.spin_interval = QSpinBox(self)
        self.spin_interval.setRange(1, 3600000)
        self.spin_interval.setValue(100)
        
        self.lbl_unit_fixed = QLabel("ms", self)
        
        fixed_lay.addWidget(QLabel("Intervalo:", self))
        fixed_lay.addWidget(self.spin_interval)
        fixed_lay.addWidget(self.lbl_unit_fixed)
        time_layout.addWidget(self.fixed_widget, 1)

        # Sub-container for random interval
        self.random_widget = QWidget(self)
        random_lay = QHBoxLayout(self.random_widget)
        random_lay.setContentsMargins(0, 0, 0, 0)
        random_lay.setSpacing(5)
        
        self.spin_min = QSpinBox(self)
        self.spin_min.setRange(1, 3600000)
        self.spin_min.setValue(900)

        self.lbl_unit_min = QLabel("ms", self)

        self.spin_max = QSpinBox(self)
        self.spin_max.setRange(1, 3600000)
        self.spin_max.setValue(1100)

        self.lbl_unit_max = QLabel("ms", self)

        random_lay.addWidget(QLabel("Mín:", self))
        random_lay.addWidget(self.spin_min)
        random_lay.addWidget(self.lbl_unit_min)
        random_lay.addWidget(QLabel("Máx:", self))
        random_lay.addWidget(self.spin_max)
        random_lay.addWidget(self.lbl_unit_max)
        time_layout.addWidget(self.random_widget, 2)
        self.random_widget.setVisible(False)  # Hide initially

        time_outer_layout.addLayout(time_layout)

        # Safety limit row
        safety_layout = QHBoxLayout()
        safety_layout.setSpacing(8)
        lbl_safety = QLabel("Limite mínimo de segurança:", self)
        lbl_safety.setStyleSheet("color: #a6adc8; font-size: 12px;")
        self.spin_safety_limit = QSpinBox(self)
        self.spin_safety_limit.setRange(1, 5000)
        self.spin_safety_limit.setValue(10)
        self.spin_safety_limit.setSuffix(" ms")
        self.spin_safety_limit.setToolTip(
            "Intervalo mínimo obrigatório entre ações (aplicado em Mouse, Teclado e Múltiplos Pontos)."
        )
        safety_layout.addWidget(lbl_safety)
        safety_layout.addWidget(self.spin_safety_limit)
        safety_layout.addStretch()
        time_outer_layout.addLayout(safety_layout)

        top_layout.addWidget(time_group)

        # Tabs for Clicker modes
        self.tabs = QTabWidget(self)
        self.mouse_panel = MousePanel(self)
        self.key_panel = KeyPanel(self)
        self.points_panel = PointsPanel(self)
        self.humanization_panel = HumanizationPanel(self)

        self.tabs.addTab(self.mouse_panel, "Mouse")
        self.tabs.addTab(self.key_panel, "Teclado")
        self.tabs.addTab(self.points_panel, "Múltiplos Pontos")
        self.tabs.addTab(self.humanization_panel, "Humanização")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        
        top_layout.addWidget(self.tabs)
        self.right_splitter.addWidget(top_container)

        # Log Panel (Bottom, collapsed by default)
        self.log_panel = LogPanel(self)
        self.log_panel.toggled.connect(self._on_log_toggled)
        self.right_splitter.addWidget(self.log_panel)

        # Set splitter sizes (collapsed initially)
        self.right_splitter.setSizes([580, 34])
        main_layout.addWidget(self.right_splitter, 1)

        # Connect GUI events
        self.combo_interval_type.currentIndexChanged.connect(self._on_interval_type_changed)
        self.combo_time_unit.currentIndexChanged.connect(self._on_time_unit_changed)
        self.combo_tips.currentIndexChanged.connect(self._on_tip_topic_changed)
        self.btn_start.clicked.connect(self.start_automation)
        self.btn_pause.clicked.connect(self.toggle_pause)
        self.btn_stop.clicked.connect(self.stop_automation)
        
        # Set initial suffixes
        self._on_time_unit_changed(0)
        self._on_tip_topic_changed(0)
        
        self.btn_save_profile.clicked.connect(self.save_profile)
        self.btn_load_profile.clicked.connect(self.load_profile)
        self.btn_export_profile.clicked.connect(self.export_profile_json)
        self.btn_import_profile.clicked.connect(self.import_profile_json)

    def _on_log_toggled(self, expanded: bool):
        if expanded:
            self.right_splitter.setSizes([430, 170])
        else:
            self.right_splitter.setSizes([580, 34])

    def _on_interval_type_changed(self, index):
        is_random = (index == 1)
        self.fixed_widget.setVisible(not is_random)
        self.random_widget.setVisible(is_random)

    def _on_time_unit_changed(self, index):
        unit = self.combo_time_unit.currentText()
        self.lbl_unit_fixed.setText(unit)
        self.lbl_unit_min.setText(unit)
        self.lbl_unit_max.setText(unit)

    def _on_tab_changed(self, index: int):
        mode_map = {0: 'mouse', 1: 'keyboard', 2: 'points'}
        if index in mode_map:
            self._last_exec_mode = mode_map[index]

    def _on_tip_topic_changed(self, index):
        explanations = {
            0: "<b>Mouse:</b> Automatiza cliques (simples/duplos) na posição atual ou em coordenadas fixas capturadas.",
            1: "<b>Teclado:</b> Simula teclas simples, combinações (ex: Ctrl+C) ou sequências com atrasos locais.",
            2: "<b>Múltiplos Pontos:</b> Sequência de cliques em locais diferentes. Ignora o atraso global e usa tempos locais.",
            3: "<b>Humanização:</b> Jitter de coordenadas, movimento suave, duração aleatória, foco por aplicativo e gatilho de pixel.",
            4: "<b>Atalhos Globais:</b> Teclas rápidas de controle:<br>• <b>F6:</b> Iniciar/Retomar<br>• <b>F7:</b> Pausar<br>• <b>F8:</b> Parar"
        }
        self.lbl_tip_desc.setText(explanations.get(index, ""))

    def setup_hotkeys(self):
        """Registers default global hotkeys."""
        # F6: Start/Resume
        self.hk_start_id = self.hotkey_listener.register_hotkey([], 0x75) # 0x75 is VK_F6
        # F7: Pause
        self.hk_pause_id = self.hotkey_listener.register_hotkey([], 0x76) # 0x76 is VK_F7
        # F8: Stop
        self.hk_stop_id = self.hotkey_listener.register_hotkey([], 0x77) # 0x77 is VK_F8

        # Connect signals
        self.hotkey_listener.hotkey_pressed.connect(self._on_hotkey_triggered)
        
        # Start hotkey thread
        self.hotkey_listener.start()

    @pyqtSlot(int)
    def _on_hotkey_triggered(self, hotkey_id):
        """Callback when global hotkey is fired."""
        if hotkey_id == self.hk_start_id:
            if not self.executor.is_active:
                self.start_automation()
            elif self.executor.is_paused():
                self.toggle_pause()
        elif hotkey_id == self.hk_pause_id:
            if self.executor.is_active and not self.executor.is_paused():
                self.toggle_pause()
        elif hotkey_id == self.hk_stop_id:
            if self.executor.is_active:
                self.stop_automation()

    def get_full_config(self) -> dict:
        """Assembles the entire state of the GUI into a settings dictionary."""
        # Time config
        time_cfg = {
            'interval_type': 'random' if self.combo_interval_type.currentIndex() == 1 else 'fixed',
            'unit': self.combo_time_unit.currentText(),
            'interval_ms': self.spin_interval.value(),
            'min_ms': self.spin_min.value(),
            'max_ms': self.spin_max.value(),
            'safety_limit_ms': self.spin_safety_limit.value()
        }

        # Active mode (falls back to last execution tab when user is on Humanização tab)
        tab_idx = self.tabs.currentIndex()
        mode_map = {0: 'mouse', 1: 'keyboard', 2: 'points'}
        mode = mode_map.get(tab_idx, self._last_exec_mode)

        return {
            'mode': mode,
            'monitor': self.combo_monitor.currentData(),
            'time_config': time_cfg,
            'mouse_config': self.mouse_panel.get_config(),
            'key_config': self.key_panel.get_config(),
            'points_config': self.points_panel.get_config(),
            'humanization_config': self.humanization_panel.get_config()
        }

    def set_full_config(self, data: dict):
        """Applies configuration dictionary back to GUI inputs."""
        try:
            # Mode
            mode = data.get('mode', 'mouse')
            mode_rev_map = {'mouse': 0, 'keyboard': 1, 'points': 2}
            self.tabs.setCurrentIndex(mode_rev_map.get(mode, 0))

            # Time Config
            time_cfg = data.get('time_config', {})
            interval_type = time_cfg.get('interval_type', 'fixed')
            self.combo_interval_type.setCurrentIndex(1 if interval_type == 'random' else 0)
            
            unit = time_cfg.get('unit', 'ms')
            self.combo_time_unit.setCurrentText(unit)
            self._on_time_unit_changed(self.combo_time_unit.currentIndex())

            self.spin_interval.setValue(time_cfg.get('interval_ms', 100))
            self.spin_min.setValue(time_cfg.get('min_ms', 900))
            self.spin_max.setValue(time_cfg.get('max_ms', 1100))
            self.spin_safety_limit.setValue(time_cfg.get('safety_limit_ms', 10))

            # Panels configs
            if 'mouse_config' in data:
                self.mouse_panel.set_config(data['mouse_config'])
            if 'key_config' in data:
                self.key_panel.set_config(data['key_config'])
            if 'points_config' in data:
                self.points_panel.set_config(data['points_config'])
            if 'humanization_config' in data:
                self.humanization_panel.set_config(data['humanization_config'])
            
            # Monitor
            monitor = data.get('monitor', 'all')
            idx = self.combo_monitor.findData(monitor)
            if idx != -1:
                self.combo_monitor.setCurrentIndex(idx)
            
            self.log_panel.log('success', "Configurações carregadas.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao ler os dados do perfil:\n{str(e)}")

    def _get_selected_monitor_bounds(self) -> dict | None:
        """Snapshots the selected monitor geometry on the UI thread for thread-safe worker use."""
        monitor_idx = self.combo_monitor.currentData()
        if monitor_idx == 'all':
            return None
        from PyQt6.QtWidgets import QApplication
        screens = QApplication.screens()
        if 0 <= monitor_idx < len(screens):
            geom = screens[monitor_idx].geometry()
            return {
                'x': geom.x(),
                'y': geom.y(),
                'width': geom.width(),
                'height': geom.height()
            }
        return None

    def start_automation(self):
        """Launches the execution worker thread."""
        if self.executor.is_active:
            return

        config = self.get_full_config()
        config['monitor_bounds'] = self._get_selected_monitor_bounds()
        self.executor.configure(config)
        self.executor.start()

    def toggle_pause(self):
        """Toggles between paused and resuming execution."""
        if not self.executor.is_active:
            return
            
        if self.executor.is_paused():
            self.executor.resume()
        else:
            self.executor.pause()

    def stop_automation(self):
        """Immediately halts automation thread."""
        if self.executor.is_active:
            self.executor.stop()

    def _on_executor_status_changed(self, status):
        """Updates GUI buttons and status label based on execution state."""
        if status == 'running':
            self.lbl_status.setText("Status: <font color='#a6e3a1'><b>EXECUTANDO</b></font>")
            self.btn_start.setEnabled(False)
            self.btn_pause.setEnabled(True)
            self.btn_pause.setText("Pausar (F7)")
            self.btn_stop.setEnabled(True)
            self._set_inputs_enabled(False)
        elif status == 'paused':
            self.lbl_status.setText("Status: <font color='#f9e2af'><b>PAUSADO</b></font>")
            self.btn_start.setEnabled(False)
            self.btn_pause.setEnabled(True)
            self.btn_pause.setText("Retomar (F7)")
            self.btn_stop.setEnabled(True)
        elif status == 'stopped':
            self.lbl_status.setText("Status: <font color='#f38ba8'><b>PARADO</b></font>")
            self.btn_start.setEnabled(True)
            self.btn_pause.setEnabled(False)
            self.btn_pause.setText("Pausar (F7)")
            self.btn_stop.setEnabled(False)
            self._set_inputs_enabled(True)

    def _set_inputs_enabled(self, enabled: bool):
        """Locks/unlocks input controls during execution."""
        self.tabs.setEnabled(enabled)
        self.combo_interval_type.setEnabled(enabled)
        self.combo_time_unit.setEnabled(enabled)
        self.spin_interval.setEnabled(enabled)
        self.spin_min.setEnabled(enabled)
        self.spin_max.setEnabled(enabled)
        self.spin_safety_limit.setEnabled(enabled)
        self.btn_load_profile.setEnabled(enabled)
        self.btn_import_profile.setEnabled(enabled)
        self.combo_monitor.setEnabled(enabled)

    # Profiles operations
    def save_profile(self):
        """Saves current GUI configuration as default.json locally."""
        data = self.get_full_config()
        filepath = os.path.join(os.getcwd(), "default_profile.json")
        if ProfileManager.save_profile(filepath, data):
            self.log_panel.log('success', f"Perfil padrão salvo em: {filepath}")

    def load_profile(self):
        """Loads default.json configuration."""
        filepath = os.path.join(os.getcwd(), "default_profile.json")
        if not os.path.exists(filepath):
            self.log_panel.log('warning', "Nenhum perfil padrão (default_profile.json) encontrado no diretório local.")
            return
        data = ProfileManager.load_profile(filepath)
        if data:
            self.set_full_config(data)

    def export_profile_json(self):
        """Saves current GUI configuration to a file selected by user."""
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Exportar Perfil", "", "Arquivos JSON (*.json);;Todos os Arquivos (*)"
        )
        if filepath:
            data = self.get_full_config()
            if ProfileManager.save_profile(filepath, data):
                self.log_panel.log('success', f"Perfil exportado: {filepath}")

    def import_profile_json(self):
        """Loads configuration from file selected by user."""
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Importar Perfil", "", "Arquivos JSON (*.json);;Todos os Arquivos (*)"
        )
        if filepath:
            data = ProfileManager.load_profile(filepath)
            if data:
                self.set_full_config(data)

    def closeEvent(self, event):
        """Ensure all threads and Windows API listener handles close cleanly."""
        self.executor.stop()
        self.hotkey_listener.stop()
        event.accept()
