import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QComboBox, QSpinBox, QPushButton, QTabWidget,
    QFileDialog, QMessageBox, QSplitter, QListView, QStyledItemDelegate,
    QGridLayout, QInputDialog, QSystemTrayIcon, QMenu, QApplication, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSlot, QTimer
from PyQt6.QtGui import QIcon, QAction

def get_asset_path(relative_path: str) -> str:
    """Returns the absolute path to an asset, handling PyInstaller packaging."""
    import sys
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(base_dir, relative_path)

from core.executor import AutoClickerExecutor
from core.hotkey_listener import GlobalHotkeyListener, resolve_hold_vk, is_vk_pressed
from core.macro_runner import MacroRunner
from core.profile_manager import ProfileManager
from gui.widgets.mouse_panel import MousePanel
from gui.widgets.key_panel import KeyPanel
from gui.widgets.points_panel import PointsPanel
from gui.widgets.humanization_panel import HumanizationPanel
from gui.widgets.macro_panel import MacroPanel
from gui.widgets.log_panel import LogPanel
from gui.widgets.mini_hud import MiniHudWindow
from gui.widgets.hotkeys_dialog import HotkeysDialog
from gui.styles import DARK_THEME_QSS

class MainWindow(QMainWindow):
    """Main window integrating all widgets, profiles, executors, and hotkey listeners."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AutoClicker Pro - Leve & Seguro")
        self.resize(920, 740)
        self.setMinimumSize(880, 680)
        self.setStyleSheet(DARK_THEME_QSS)

        # Set window icon
        icon_path = get_asset_path("icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # Core components
        self.executor = AutoClickerExecutor(self)
        self.hotkey_listener = GlobalHotkeyListener(self)
        self.macro_runner = MacroRunner(self)
        self._last_exec_mode = 'mouse'
        self._profiles_dir = os.path.join(os.getcwd(), "profiles")
        self._updating_profile_combo = False
        self._force_quit = False

        # Configurable hotkeys + Hold-to-Click + Macro triggers state
        self.hotkeys_config = {
            "start": "F6",
            "pause": "F7",
            "stop": "F8",
            "hold_mode_enabled": False,
            "hold_key": "mouse_x1",
        }
        self._hotkey_ids = {}
        self._macro_hotkey_map: dict[int, dict] = {}
        self._polled_macros: list[dict] = []
        self._polled_macro_pressed: dict[str, bool] = {}
        self._hold_vk: int | None = None
        self._hold_active = False

        self._hold_timer = QTimer(self)
        self._hold_timer.setInterval(30)
        self._hold_timer.timeout.connect(self._poll_hold_key)

        self._macro_poll_timer = QTimer(self)
        self._macro_poll_timer.setInterval(30)
        self._macro_poll_timer.timeout.connect(self._poll_macro_triggers)

        self.mini_hud = MiniHudWindow()
        self.mini_hud.start_clicked.connect(self.start_automation)
        self.mini_hud.pause_clicked.connect(self.toggle_pause)
        self.mini_hud.stop_clicked.connect(self.stop_automation)
        self.mini_hud.restore_clicked.connect(self.restore_from_mini_hud)

        self.init_ui()
        self._setup_tray_icon()
        self.hotkey_listener.hotkey_pressed.connect(self._on_hotkey_triggered)
        self.hotkey_listener.registration_failed.connect(lambda msg: self.log_panel.log('warning', msg))
        self.apply_hotkeys_config(self.hotkeys_config)

        # Connect executor and macro runner signals
        self.executor.log_message.connect(self.log_panel.log)
        self.executor.status_changed.connect(self._on_executor_status_changed)
        self.executor.stats_updated.connect(self._on_stats_updated)
        self.macro_runner.log_message.connect(self.log_panel.log)

        # Populate named profiles (or auto-load legacy default_profile.json)
        self._refresh_profiles_combo()
        default_profile_path = os.path.join(os.getcwd(), "default_profile.json")
        if self.combo_profiles.count() > 0:
            self._load_selected_profile(0)
        elif os.path.exists(default_profile_path):
            self.load_profile()

    def init_ui(self):
        # Main central widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        # Main layout (Split horizontal layout)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Left Panel wrapped in a QScrollArea so buttons never squish or overlap
        left_scroll = QScrollArea(self)
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_scroll.setFixedWidth(240)

        left_panel = QWidget(left_scroll)
        left_panel.setStyleSheet("QPushButton { padding: 4px 6px; min-height: 18px; }")
        left_scroll.setWidget(left_panel)

        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 14, 0)
        left_layout.setSpacing(8)

        # 1. Execution Group
        exec_group = QGroupBox("Controles", left_panel)
        exec_layout = QVBoxLayout(exec_group)
        exec_layout.setContentsMargins(8, 12, 8, 8)
        exec_layout.setSpacing(6)

        self.btn_start = QPushButton("Iniciar (F6)", exec_group)
        self.btn_start.setObjectName("btn_start")
        self.btn_start.setFixedHeight(32)
        
        self.btn_pause = QPushButton("Pausar (F7)", exec_group)
        self.btn_pause.setObjectName("btn_pause")
        self.btn_pause.setFixedHeight(28)
        self.btn_pause.setEnabled(False)

        self.btn_stop = QPushButton("Parar (F8)", exec_group)
        self.btn_stop.setObjectName("btn_stop")
        self.btn_stop.setFixedHeight(32)
        self.btn_stop.setEnabled(False)

        self.lbl_status = QLabel("Status: <b>PARADO</b>", exec_group)
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("font-size: 13px; color: #a6adc8; padding: 2px;")

        self.btn_hotkeys = QPushButton("Atalhos / Hold", exec_group)
        self.btn_hotkeys.setFixedHeight(26)

        hud_row = QHBoxLayout()
        hud_row.setSpacing(4)
        self.btn_mini_hud = QPushButton("Mini-HUD", exec_group)
        self.btn_mini_hud.setFixedHeight(26)
        self.btn_tray = QPushButton("Bandeja", exec_group)
        self.btn_tray.setFixedHeight(26)
        hud_row.addWidget(self.btn_mini_hud)
        hud_row.addWidget(self.btn_tray)

        exec_layout.addWidget(self.btn_start)
        exec_layout.addWidget(self.btn_pause)
        exec_layout.addWidget(self.btn_stop)
        exec_layout.addWidget(self.lbl_status)
        exec_layout.addWidget(self.btn_hotkeys)
        exec_layout.addLayout(hud_row)
        left_layout.addWidget(exec_group)

        # 2. Profiles Group (Named profiles manager + Import/Export)
        profile_group = QGroupBox("Perfis", left_panel)
        profile_outer = QVBoxLayout(profile_group)
        profile_outer.setContentsMargins(8, 12, 8, 8)
        profile_outer.setSpacing(6)

        self.combo_profiles = QComboBox(profile_group)
        self.combo_profiles.setView(QListView())
        self.combo_profiles.setItemDelegate(QStyledItemDelegate())
        profile_outer.addWidget(self.combo_profiles)

        profile_layout = QGridLayout()
        profile_layout.setSpacing(5)

        self.btn_save_profile = QPushButton("Salvar", profile_group)
        self.btn_new_profile = QPushButton("Novo", profile_group)
        self.btn_dup_profile = QPushButton("Duplicar", profile_group)
        self.btn_ren_profile = QPushButton("Renomear", profile_group)
        self.btn_del_profile = QPushButton("Excluir", profile_group)
        self.btn_import_profile = QPushButton("Importar", profile_group)
        self.btn_export_profile = QPushButton("Exportar", profile_group)

        for btn in [
            self.btn_save_profile, self.btn_new_profile, self.btn_dup_profile,
            self.btn_ren_profile, self.btn_del_profile,
            self.btn_import_profile, self.btn_export_profile
        ]:
            btn.setFixedHeight(26)

        profile_layout.addWidget(self.btn_save_profile, 0, 0)
        profile_layout.addWidget(self.btn_new_profile, 0, 1)
        profile_layout.addWidget(self.btn_dup_profile, 1, 0)
        profile_layout.addWidget(self.btn_ren_profile, 1, 1)
        profile_layout.addWidget(self.btn_del_profile, 2, 0, 1, 2)
        profile_layout.addWidget(self.btn_import_profile, 3, 0)
        profile_layout.addWidget(self.btn_export_profile, 3, 1)
        profile_outer.addLayout(profile_layout)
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
        self.combo_tips.addItems(["Mouse", "Teclado", "Múltiplos Pontos", "Macros", "Humanização", "Atalhos Globais"])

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
        
        lbl_version = QLabel("Versão: 1.6.1", self)
        lbl_version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_version.setStyleSheet("color: #a6adc8; font-weight: bold; font-size: 11px;")
        
        version_layout.addWidget(lbl_version)
        left_layout.addWidget(version_group)

        left_layout.addStretch()
        main_layout.addWidget(left_scroll)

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
        self.macro_panel = MacroPanel(self)

        self.tabs.addTab(self.mouse_panel, "Mouse")
        self.tabs.addTab(self.key_panel, "Teclado")
        self.tabs.addTab(self.points_panel, "Múltiplos Pontos")
        self.tabs.addTab(self.macro_panel, "Macros")
        self.tabs.addTab(self.humanization_panel, "Humanização")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.macro_panel.macros_changed.connect(self._sync_macro_hotkeys)
        self.macro_panel.test_macro_requested.connect(self._on_test_macro)
        
        top_layout.addWidget(self.tabs)

        # Real-time Statistics Bar
        self.lbl_stats_bar = QLabel("Ações: 0  |  Ciclos: 0  |  Tempo: 00:00  |  CPS: 0.0", self)
        self.lbl_stats_bar.setStyleSheet(
            "background-color: #11111b; border: 1px solid #313244; border-radius: 4px; "
            "padding: 4px 10px; color: #a6adc8; font-family: Consolas; font-size: 12px;"
        )
        top_layout.addWidget(self.lbl_stats_bar)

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
        self.btn_hotkeys.clicked.connect(self.open_hotkeys_dialog)
        self.btn_mini_hud.clicked.connect(self.open_mini_hud)
        self.btn_tray.clicked.connect(self.minimize_to_tray)

        # Keep visual points overlay synced when jitter changes
        self.humanization_panel.chk_jitter.toggled.connect(lambda _: self.points_panel.refresh_points_overlay())
        self.humanization_panel.spin_jitter_radius.valueChanged.connect(lambda _: self.points_panel.refresh_points_overlay())
        
        # Set initial suffixes
        self._on_time_unit_changed(0)
        self._on_tip_topic_changed(0)
        
        self.combo_profiles.currentIndexChanged.connect(self._load_selected_profile)
        self.btn_save_profile.clicked.connect(self.save_profile)
        self.btn_new_profile.clicked.connect(self.create_new_profile)
        self.btn_dup_profile.clicked.connect(self.duplicate_current_profile)
        self.btn_ren_profile.clicked.connect(self.rename_current_profile)
        self.btn_del_profile.clicked.connect(self.delete_current_profile)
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
            3: "<b>Macros:</b> Salve sequências de teclas com atrasos individuais (ms/s/min), anti-detecção e hotkey capturada ao pressionar.",
            4: "<b>Humanização:</b> Jitter de coordenadas, movimento suave, duração aleatória, foco por aplicativo e gatilho de pixel.",
            5: "<b>Atalhos Globais:</b> Teclas rápidas de controle:<br>• <b>F6:</b> Iniciar/Retomar<br>• <b>F7:</b> Pausar<br>• <b>F8:</b> Parar"
        }
        self.lbl_tip_desc.setText(explanations.get(index, ""))

    def _setup_tray_icon(self):
        """Creates the Windows System Tray icon and quick context menu."""
        self.tray_icon = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        icon_path = get_asset_path("icon.png")
        tray_icon = QIcon(icon_path) if os.path.exists(icon_path) else self.windowIcon()
        self.tray_icon = QSystemTrayIcon(tray_icon, self)
        self.tray_icon.setToolTip("AutoClicker Pro")

        menu = QMenu(self)
        act_show = QAction("Mostrar Janela", self)
        act_hud = QAction("Mini-HUD Flutuante", self)
        act_start = QAction("Iniciar / Retomar", self)
        act_pause = QAction("Pausar", self)
        act_stop = QAction("Parar", self)
        act_quit = QAction("Sair", self)

        act_show.triggered.connect(self.restore_from_mini_hud)
        act_hud.triggered.connect(self.open_mini_hud)
        act_start.triggered.connect(self.start_automation)
        act_pause.triggered.connect(self.toggle_pause)
        act_stop.triggered.connect(self.stop_automation)
        act_quit.triggered.connect(self._quit_application)

        menu.addAction(act_show)
        menu.addAction(act_hud)
        menu.addSeparator()
        menu.addAction(act_start)
        menu.addAction(act_pause)
        menu.addAction(act_stop)
        menu.addSeparator()
        menu.addAction(act_quit)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.restore_from_mini_hud()

    def minimize_to_tray(self):
        if self.tray_icon:
            self.hide()
            self.tray_icon.showMessage(
                "AutoClicker Pro",
                "Aplicativo minimizado na bandeja do sistema.",
                QSystemTrayIcon.MessageIcon.Information,
                1800,
            )

    def open_mini_hud(self):
        self.hide()
        self.mini_hud.show()
        self.mini_hud.raise_()

    def restore_from_mini_hud(self):
        self.mini_hud.hide()
        self.showMaximized()
        self.activateWindow()
        self.raise_()

    def _quit_application(self):
        self._force_quit = True
        self.close()
        QApplication.quit()

    def open_hotkeys_dialog(self):
        dlg = HotkeysDialog(self.hotkeys_config, self)
        if dlg.exec():
            self.apply_hotkeys_config(dlg.get_config())

    def apply_hotkeys_config(self, cfg: dict):
        """Applies custom global hotkeys and Hold-to-Click polling settings."""
        self.hotkeys_config = {
            "start": cfg.get("start", "F6"),
            "pause": cfg.get("pause", "F7"),
            "stop": cfg.get("stop", "F8"),
            "hold_mode_enabled": bool(cfg.get("hold_mode_enabled", False)),
            "hold_key": cfg.get("hold_key", "mouse_x1"),
        }

        bindings = {
            "start": self.hotkeys_config["start"],
            "pause": self.hotkeys_config["pause"],
            "stop": self.hotkeys_config["stop"],
        }

        # Collect active macros for global hotkey registration or polling
        self._macro_hotkey_map.clear()
        self._polled_macros.clear()
        self._polled_macro_pressed.clear()
        macros_by_key: dict[str, dict] = {}

        if hasattr(self, "macro_panel"):
            m_cfg = self.macro_panel.get_config()
            if m_cfg.get("enabled", False):
                for idx, m in enumerate(m_cfg.get("macros", [])):
                    if not m.get("enabled", True):
                        continue
                    hk = (m.get("hotkey") or "").strip()
                    if not hk:
                        continue
                    is_mouse_btn = hk.lower() in ("mouse_x1", "mouse_x2", "mouse_middle")
                    if m.get("trigger_mode") == "hold" or is_mouse_btn:
                        try:
                            vk = resolve_hold_vk(hk)
                            self._polled_macros.append({"macro": m, "vk": vk})
                        except ValueError:
                            pass
                    else:
                        bkey = f"macro:{idx}"
                        bindings[bkey] = hk
                        macros_by_key[bkey] = m

        self._hotkey_ids = self.hotkey_listener.reconfigure_hotkeys(bindings)
        for bkey, m in macros_by_key.items():
            h_id = self._hotkey_ids.get(bkey)
            if h_id is not None:
                self._macro_hotkey_map[h_id] = m

        if self._polled_macros:
            self._macro_poll_timer.start()
        else:
            self._macro_poll_timer.stop()

        self.btn_start.setText(f"Iniciar ({bindings['start']})")
        self.btn_pause.setText(f"Pausar ({bindings['pause']})")
        self.btn_stop.setText(f"Parar ({bindings['stop']})")

        # Configure Hold-to-Click timer
        self._hold_active = False
        if self.hotkeys_config["hold_mode_enabled"]:
            try:
                self._hold_vk = resolve_hold_vk(self.hotkeys_config["hold_key"])
                self._hold_timer.start()
                self.log_panel.log('success', f"Modo Hold-to-Click ativo ({self.hotkeys_config['hold_key']}).")
            except ValueError as e:
                self._hold_vk = None
                self._hold_timer.stop()
                self.log_panel.log('warning', str(e))
        else:
            self._hold_vk = None
            self._hold_timer.stop()

        self.log_panel.log(
            'success',
            f"Atalhos: {bindings['start']} = Iniciar | {bindings['pause']} = Pausar | {bindings['stop']} = Parar"
        )

    def _poll_hold_key(self):
        if self._hold_vk is None:
            return
        pressed = is_vk_pressed(self._hold_vk)
        if pressed and not self._hold_active:
            self._hold_active = True
            if not self.executor.is_active:
                self.start_automation()
        elif not pressed and self._hold_active:
            self._hold_active = False
            if self.executor.is_active:
                self.stop_automation()

    def _sync_macro_hotkeys(self):
        """Re-registers hotkeys whenever macros or their enabled toggle change."""
        self.apply_hotkeys_config(self.hotkeys_config)
        m_cfg = self.macro_panel.get_config()
        if m_cfg.get("enabled", False):
            active_count = len(self._macro_hotkey_map) + len(self._polled_macros)
            self.log_panel.log('success', f"Escuta de Macros ativada ({active_count} macro(s) ativa(s)).")
        else:
            self.log_panel.log('info', "Escuta de Macros desativada.")

    def _get_macro_target_app(self) -> str:
        hcfg = self.humanization_panel.get_config()
        if hcfg.get("target_app_enabled"):
            return (hcfg.get("target_app") or "").strip()
        return ""

    def _on_test_macro(self, macro: dict):
        self.log_panel.log('info', f"Testando macro '{macro.get('name', 'Macro')}'...")
        self.macro_runner.trigger_macro(
            macro,
            safety_limit_ms=self.spin_safety_limit.value(),
            target_app="",
        )

    def _poll_macro_triggers(self):
        if not self._polled_macros:
            return
        safety = self.spin_safety_limit.value()
        target_app = self._get_macro_target_app()
        for entry in self._polled_macros:
            m = entry["macro"]
            vk = entry["vk"]
            name = m.get("name", "Macro")
            pressed = is_vk_pressed(vk)
            was_pressed = self._polled_macro_pressed.get(name, False)

            if pressed and not was_pressed:
                self._polled_macro_pressed[name] = True
                repeat_fn = (lambda v=vk: is_vk_pressed(v)) if m.get("trigger_mode") == "hold" else None
                self.macro_runner.trigger_macro(
                    m,
                    safety_limit_ms=safety,
                    target_app=target_app,
                    repeat_while_fn=repeat_fn,
                )
            elif not pressed and was_pressed:
                self._polled_macro_pressed[name] = False
                if m.get("trigger_mode") == "hold":
                    self.macro_runner.stop_macro(name)

    @pyqtSlot(int)
    def _on_hotkey_triggered(self, hotkey_id):
        """Callback when global hotkey is fired."""
        if hotkey_id == self._hotkey_ids.get("start"):
            if not self.executor.is_active:
                self.start_automation()
            elif self.executor.is_paused():
                self.toggle_pause()
        elif hotkey_id == self._hotkey_ids.get("pause"):
            if self.executor.is_active:
                self.toggle_pause()
        elif hotkey_id == self._hotkey_ids.get("stop"):
            if self.executor.is_active:
                self.stop_automation()
            self.macro_runner.stop_all()
        elif hotkey_id in self._macro_hotkey_map:
            macro = self._macro_hotkey_map[hotkey_id]
            self.macro_runner.trigger_macro(
                macro,
                safety_limit_ms=self.spin_safety_limit.value(),
                target_app=self._get_macro_target_app(),
            )

    @pyqtSlot(int, int, float)
    def _on_stats_updated(self, actions: int, cycles: int, elapsed: float):
        mins, secs = divmod(int(elapsed), 60)
        cps = (actions / elapsed) if elapsed > 0.05 else 0.0
        self.lbl_stats_bar.setText(
            f"Ações: {actions}  |  Ciclos: {cycles}  |  Tempo: {mins:02d}:{secs:02d}  |  CPS: {cps:.1f}"
        )
        self.mini_hud.update_stats(actions, cycles, elapsed)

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
            'humanization_config': self.humanization_panel.get_config(),
            'macros_config': self.macro_panel.get_config(),
            'hotkeys_config': dict(self.hotkeys_config)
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
            if 'macros_config' in data:
                self.macro_panel.set_config(data['macros_config'])
            if 'hotkeys_config' in data:
                self.apply_hotkeys_config(data['hotkeys_config'])
            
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
        """Updates GUI buttons, Mini-HUD, and status label based on execution state."""
        pause_hk = self.hotkeys_config.get("pause", "F7")
        if status == 'running':
            self.lbl_status.setText("Status: <font color='#a6e3a1'><b>EXECUTANDO</b></font>")
            self.btn_start.setEnabled(False)
            self.btn_pause.setEnabled(True)
            self.btn_pause.setText(f"Pausar ({pause_hk})")
            self.btn_stop.setEnabled(True)
            self._set_inputs_enabled(False)
        elif status == 'paused':
            self.lbl_status.setText("Status: <font color='#f9e2af'><b>PAUSADO</b></font>")
            self.btn_start.setEnabled(False)
            self.btn_pause.setEnabled(True)
            self.btn_pause.setText(f"Retomar ({pause_hk})")
            self.btn_stop.setEnabled(True)
        elif status == 'stopped':
            self.lbl_status.setText("Status: <font color='#f38ba8'><b>PARADO</b></font>")
            self.btn_start.setEnabled(True)
            self.btn_pause.setEnabled(False)
            self.btn_pause.setText(f"Pausar ({pause_hk})")
            self.btn_stop.setEnabled(False)
            self._set_inputs_enabled(True)

        self.mini_hud.update_status(status)

    def _set_inputs_enabled(self, enabled: bool):
        """Locks/unlocks input controls during execution."""
        self.tabs.setEnabled(enabled)
        self.combo_interval_type.setEnabled(enabled)
        self.combo_time_unit.setEnabled(enabled)
        self.spin_interval.setEnabled(enabled)
        self.spin_min.setEnabled(enabled)
        self.spin_max.setEnabled(enabled)
        self.spin_safety_limit.setEnabled(enabled)
        self.combo_profiles.setEnabled(enabled)
        self.btn_new_profile.setEnabled(enabled)
        self.btn_dup_profile.setEnabled(enabled)
        self.btn_ren_profile.setEnabled(enabled)
        self.btn_del_profile.setEnabled(enabled)
        self.btn_import_profile.setEnabled(enabled)
        self.btn_hotkeys.setEnabled(enabled)
        self.combo_monitor.setEnabled(enabled)

    # Named Profiles Manager
    def _refresh_profiles_combo(self, select_name: str | None = None):
        self._updating_profile_combo = True
        try:
            current = select_name or self.combo_profiles.currentText()
            self.combo_profiles.clear()
            for name in ProfileManager.list_profiles(self._profiles_dir):
                self.combo_profiles.addItem(name)
            if current:
                idx = self.combo_profiles.findText(current)
                if idx != -1:
                    self.combo_profiles.setCurrentIndex(idx)
        finally:
            self._updating_profile_combo = False

    def _load_selected_profile(self, index: int):
        if self._updating_profile_combo or index < 0:
            return
        name = self.combo_profiles.itemText(index).strip()
        if not name:
            return
        path = ProfileManager.get_profile_path(self._profiles_dir, name)
        data = ProfileManager.load_profile(path)
        if data:
            self.set_full_config(data)

    def create_new_profile(self):
        name, ok = QInputDialog.getText(self, "Novo Perfil", "Nome do novo perfil:")
        if not ok:
            return
        safe = ProfileManager.sanitize_name(name)
        if not safe:
            QMessageBox.warning(self, "Nome Inválido", "Digite um nome válido para o perfil.")
            return
        path = ProfileManager.get_profile_path(self._profiles_dir, safe)
        if ProfileManager.save_profile(path, self.get_full_config()):
            self._refresh_profiles_combo(select_name=safe)
            self.log_panel.log('success', f"Perfil '{safe}' criado.")

    def duplicate_current_profile(self):
        curr = self.combo_profiles.currentText().strip()
        if not curr:
            self.create_new_profile()
            return
        new_name, ok = QInputDialog.getText(self, "Duplicar Perfil", "Nome da cópia:", text=f"{curr}_copia")
        if not ok:
            return
        safe = ProfileManager.sanitize_name(new_name)
        if not safe:
            return
        if ProfileManager.duplicate_profile(self._profiles_dir, curr, safe):
            self._refresh_profiles_combo(select_name=safe)
            self.log_panel.log('success', f"Perfil '{curr}' duplicado para '{safe}'.")
        else:
            QMessageBox.warning(self, "Erro", "Não foi possível duplicar (verifique se o nome já existe).")

    def rename_current_profile(self):
        curr = self.combo_profiles.currentText().strip()
        if not curr:
            return
        new_name, ok = QInputDialog.getText(self, "Renomear Perfil", "Novo nome:", text=curr)
        if not ok:
            return
        safe = ProfileManager.sanitize_name(new_name)
        if not safe or safe == curr:
            return
        if ProfileManager.rename_profile(self._profiles_dir, curr, safe):
            self._refresh_profiles_combo(select_name=safe)
            self.log_panel.log('success', f"Perfil renomeado para '{safe}'.")
        else:
            QMessageBox.warning(self, "Erro", "Não foi possível renomear (verifique se o nome já existe).")

    def delete_current_profile(self):
        curr = self.combo_profiles.currentText().strip()
        if not curr:
            return
        reply = QMessageBox.question(
            self, "Excluir Perfil", f"Deseja realmente excluir o perfil '{curr}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if ProfileManager.delete_profile(self._profiles_dir, curr):
                self._refresh_profiles_combo()
                self.log_panel.log('info', f"Perfil '{curr}' excluído.")

    def save_profile(self):
        """Saves current GUI configuration to the active named profile (or creates 'Padrao')."""
        curr = self.combo_profiles.currentText().strip()
        if not curr:
            curr = "Padrao"
        path = ProfileManager.get_profile_path(self._profiles_dir, curr)
        if ProfileManager.save_profile(path, self.get_full_config()):
            self._refresh_profiles_combo(select_name=curr)
            self.log_panel.log('success', f"Perfil '{curr}' salvo.")

    def load_profile(self):
        """Loads legacy default_profile.json configuration if present."""
        filepath = os.path.join(os.getcwd(), "default_profile.json")
        if not os.path.exists(filepath):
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
        """Ensure all threads, overlays, timers, macros, HUD, and tray handles close cleanly."""
        self._hold_timer.stop()
        self._macro_poll_timer.stop()
        self.macro_runner.stop_all()
        self.executor.stop()
        self.hotkey_listener.stop()
        self.points_panel.hide_overlay()
        self.mini_hud.close()
        if self.tray_icon:
            self.tray_icon.hide()
        event.accept()
