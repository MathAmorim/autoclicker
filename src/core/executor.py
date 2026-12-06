import random
import time
import threading
from PyQt6.QtCore import QThread, pyqtSignal
from core.input_simulator import WindowsInputSimulator

class AutoClickerExecutor(QThread):
    """
    QThread responsible for running the automation loop (clicks, key presses, sequences, points).
    Communicates back to the main window through signals.
    """
    log_message = pyqtSignal(str, str)  # (level: 'info'|'warning'|'error', message)
    status_changed = pyqtSignal(str)     # 'running', 'paused', 'stopped'
    finished_loop = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = {}
        
        # Concurrency control events
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # Not paused initially
        
        self.is_active = False

    def configure(self, settings: dict):
        """Loads execution configuration settings."""
        self.settings = settings

    def stop(self):
        """Signals the loop to stop immediately."""
        self._stop_event.set()
        self._pause_event.set()  # Unblock if paused
        self.is_active = False

    def pause(self):
        """Signals the loop to pause."""
        self._pause_event.clear()
        self.status_changed.emit('paused')

    def resume(self):
        """Signals the loop to resume."""
        self._pause_event.set()
        self.status_changed.emit('running')

    def is_paused(self) -> bool:
        return not self._pause_event.is_set()

    def _sleep_interruptible(self, seconds: float) -> bool:
        """
        Sleeps for the specified seconds, but can be interrupted immediately
        by a stop event. Returns True if interrupted, False otherwise.
        """
        # wait returns True if the flag is set (which is our stop_event)
        interrupted = self._stop_event.wait(seconds)
        return interrupted

    def run(self):
        self._stop_event.clear()
        self._pause_event.set()
        self.is_active = True
        self.status_changed.emit('running')
        
        self.log_message.emit('info', "Automação iniciada.")

        mode = self.settings.get('mode', 'mouse')

        try:
            if mode == 'mouse':
                self._run_mouse_loop()
            elif mode == 'keyboard':
                self._run_keyboard_loop()
            elif mode == 'points':
                self._run_points_loop()
            else:
                self.log_message.emit('error', f"Modo desconhecido: {mode}")
        except Exception as e:
            self.log_message.emit('error', f"Erro durante execução: {str(e)}")
        finally:
            self.is_active = False
            self._stop_event.clear()
            self._pause_event.set()
            self.status_changed.emit('stopped')
            self.log_message.emit('info', "Automação finalizada.")
            self.finished_loop.emit()

    def _wait_if_paused(self) -> bool:
        """
        Blocks the thread if paused until resume() is called.
        Returns True if stop was requested during pause.
        """
        if not self._pause_event.is_set():
            self.log_message.emit('info', "Execução pausada.")
            # Wait until _pause_event is set again
            self._pause_event.wait()
            if self._stop_event.is_set():
                return True
            self.log_message.emit('info', "Execução retomada.")
        return self._stop_event.is_set()

    def _get_interval(self) -> float:
        """Calculates interval in seconds based on time config (fixed or random) and unit."""
        time_cfg = self.settings.get('time_config', {})
        interval_type = time_cfg.get('interval_type', 'fixed')
        unit = time_cfg.get('unit', 'ms')
        
        # Multiplier to convert to seconds
        if unit == 's':
            mult = 1.0
        elif unit == 'min':
            mult = 60.0
        else: # 'ms'
            mult = 0.001

        if interval_type == 'random':
            val_min = max(0.1, float(time_cfg.get('min_ms', 900)))
            val_max = max(val_min, float(time_cfg.get('max_ms', 1100)))
            return random.uniform(val_min, val_max) * mult
        else:
            val = max(0.1, float(time_cfg.get('interval_ms', 100)))
            return val * mult


    def _restrict_to_monitor(self, x: int, y: int) -> tuple[int, int]:
        """Clamps coordinate (x, y) to the geometry of the selected monitor, if applicable."""
        monitor_idx = self.settings.get('monitor', 'all')
        if monitor_idx == 'all':
            return x, y
            
        from PyQt6.QtWidgets import QApplication
        screens = QApplication.screens()
        if 0 <= monitor_idx < len(screens):
            geom = screens[monitor_idx].geometry()
            x_min = geom.x()
            x_max = geom.x() + geom.width() - 1
            y_min = geom.y()
            y_max = geom.y() + geom.height() - 1
            
            rx = max(x_min, min(x, x_max))
            ry = max(y_min, min(y, y_max))
            return rx, ry
        return x, y

    def _run_mouse_loop(self):
        mouse_cfg = self.settings.get('mouse_config', {})
        button = mouse_cfg.get('button', 'left')
        action = mouse_cfg.get('action', 'click')
        location_type = mouse_cfg.get('location_type', 'current')
        coords = mouse_cfg.get('coords', (0, 0))

        # Check safety threshold
        time_cfg = self.settings.get('time_config', {})
        min_safety = float(time_cfg.get('safety_limit_ms', 10)) / 1000.0

        while not self._stop_event.is_set():
            # Check pause state
            if self._wait_if_paused():
                break

            # Get target position
            x, y = None, None
            if location_type == 'fixed':
                x, y = coords
                x, y = self._restrict_to_monitor(x, y)
                pos_str = f"em ({x}, {y})"
            else:
                cx, cy = WindowsInputSimulator.get_cursor_position()
                rx, ry = self._restrict_to_monitor(cx, cy)
                if rx != cx or ry != cy:
                    x, y = rx, ry
                    pos_str = f"na posição atual ajustada para ({x}, {y})"
                else:
                    pos_str = "na posição atual"

            # Execute mouse action
            try:
                self.log_message.emit('info', f"Clique {button} ({action}) {pos_str}")
                WindowsInputSimulator.click_mouse(button, action, x, y)
            except Exception as e:
                self.log_message.emit('error', f"Erro no clique: {str(e)}")
                break

            # Calculate and execute delay
            delay = self._get_interval()
            if delay < min_safety:
                delay = min_safety
            
            if self._sleep_interruptible(delay):
                break

    def _run_keyboard_loop(self):
        key_cfg = self.settings.get('key_config', {})
        action_type = key_cfg.get('action_type', 'tap')
        keys_input = key_cfg.get('keys', [])  # list of key strings, or combinations

        if not keys_input:
            self.log_message.emit('warning', "Nenhuma tecla configurada para o teclado.")
            return

        while not self._stop_event.is_set():
            if self._wait_if_paused():
                break

            try:
                if action_type == 'tap':
                    # Single key tap
                    for key in keys_input:
                        self.log_message.emit('info', f"Pressionando tecla: {key}")
                        WindowsInputSimulator.tap_key(key)
                elif action_type == 'press':
                    # Press and hold keys
                    for key in keys_input:
                        self.log_message.emit('info', f"Segurando tecla: {key}")
                        WindowsInputSimulator.press_key(key)
                elif action_type == 'release':
                    # Release keys
                    for key in keys_input:
                        self.log_message.emit('info', f"Soltando tecla: {key}")
                        WindowsInputSimulator.release_key(key)
                elif action_type == 'combination':
                    # Key combination (e.g. ['ctrl', 'c'])
                    self.log_message.emit('info', f"Enviando combinação: {', '.join(keys_input)}")
                    WindowsInputSimulator.send_combination(keys_input)
                elif action_type == 'sequence':
                    # Custom sequence of keys with delays in between
                    # Format of keys_input for sequence: [{"key": "a", "delay": 500}, ...]
                    for step in keys_input:
                        if self._stop_event.is_set() or self._wait_if_paused():
                            break
                        key = step.get('key', '')
                        delay_ms = step.get('delay', 100)
                        
                        self.log_message.emit('info', f"Sequência: pressionando {key}")
                        WindowsInputSimulator.tap_key(key)
                        
                        if self._sleep_interruptible(delay_ms / 1000.0):
                            break
            except Exception as e:
                self.log_message.emit('error', f"Erro no teclado: {str(e)}")
                break

            # Normal interval delay for the loop
            delay = self._get_interval()
            if self._sleep_interruptible(delay):
                break

    def _run_points_loop(self):
        points_cfg = self.settings.get('points_config', {})
        points = points_cfg.get('points', [])  # list of dicts: {"x": 100, "y": 200, "delay": 500, "button": "left"}
        loop_mode = points_cfg.get('loop_mode', 'sequential') # sequential, cycle

        if not points:
            self.log_message.emit('warning', "Nenhum ponto de clique configurado.")
            return

        # Sequential or custom cycle points loop
        point_index = 0
        while not self._stop_event.is_set():
            if self._wait_if_paused():
                break

            # Current point details
            pt = points[point_index]
            x = pt.get('x', 0)
            y = pt.get('y', 0)
            x, y = self._restrict_to_monitor(x, y)
            button = pt.get('button', 'left')
            action = pt.get('action', 'click')
            
            # Calculate point delay in seconds based on its own value and unit
            pt_delay_val = float(pt.get('delay', 500))
            pt_unit = pt.get('unit', 'ms')
            if pt_unit == 's':
                pt_delay = pt_delay_val
            elif pt_unit == 'min':
                pt_delay = pt_delay_val * 60.0
            else: # 'ms'
                pt_delay = pt_delay_val * 0.001

            try:
                pt_name = pt.get('name', '-')
                pt_name_str = f" [{pt_name}]" if pt_name and pt_name != "-" else ""
                self.log_message.emit('info', f"Ponto {point_index + 1}{pt_name_str}: Clique {button} em ({x}, {y})")
                WindowsInputSimulator.click_mouse(button, action, x, y)
            except Exception as e:
                self.log_message.emit('error', f"Erro no clique do ponto: {str(e)}")
                break

            # Sleep only custom delay for this point (ignore global delay completely)
            if self._sleep_interruptible(pt_delay):
                break

            # Advance index
            point_index = (point_index + 1) % len(points)
            
            # If sequential (run once per cycle), we could break or loop. Standard is continuous loop of the points sequence.
            # If we need single sequence execution, we can handle it via settings.
            if loop_mode == 'once' and point_index == 0:
                self.log_message.emit('info', "Sequência de múltiplos pontos executada uma vez.")
                break
