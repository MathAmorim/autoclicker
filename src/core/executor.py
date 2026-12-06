import random
import time
import threading
from PyQt6.QtCore import QThread, pyqtSignal
from core.input_simulator import WindowsInputSimulator
from core.humanizer import apply_coordinate_jitter, apply_delay_jitter, random_hold_duration
from core.window_utils import is_target_window_focused, get_pixel_rgb, color_matches

class AutoClickerExecutor(QThread):
    """
    QThread responsible for running the automation loop (clicks, key presses, sequences, points).
    Communicates back to the main window through signals.
    """
    log_message = pyqtSignal(str, str)       # (level: 'info'|'warning'|'error', message)
    status_changed = pyqtSignal(str)          # 'running', 'paused', 'stopped'
    stats_updated = pyqtSignal(int, int, float)  # (actions_count, cycles_count, elapsed_seconds)
    finished_loop = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = {}
        
        # Concurrency control events
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # Not paused initially
        
        self.is_active = False
        self._waiting_for_focus = False
        self._waiting_for_pixel = False
        self._actions_count = 0
        self._cycles_count = 0
        self._start_time = 0.0
        self._last_stats_emit = 0.0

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
        self._waiting_for_focus = False
        self._waiting_for_pixel = False
        self._actions_count = 0
        self._cycles_count = 0
        self._start_time = time.monotonic()
        self._last_stats_emit = 0.0
        self.is_active = True
        self.status_changed.emit('running')
        self.stats_updated.emit(0, 0, 0.0)
        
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
            elapsed = max(0.0, time.monotonic() - self._start_time) if self._start_time else 0.0
            self.stats_updated.emit(self._actions_count, self._cycles_count, elapsed)
            self.status_changed.emit('stopped')
            self.log_message.emit('info', "Automação finalizada.")
            self.finished_loop.emit()

    def _record_action(self, cycle_done: bool = False):
        """Increments execution counters and emits throttled stats updates."""
        self._actions_count += 1
        if cycle_done:
            self._cycles_count += 1
        now = time.monotonic()
        if (now - self._last_stats_emit) >= 0.2:
            self._last_stats_emit = now
            elapsed = max(0.0, now - self._start_time) if self._start_time else 0.0
            self.stats_updated.emit(self._actions_count, self._cycles_count, elapsed)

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


    def _get_safety_limit_sec(self) -> float:
        """Returns the minimum safe interval in seconds (at least 1ms)."""
        time_cfg = self.settings.get('time_config', {})
        safety_ms = max(1.0, float(time_cfg.get('safety_limit_ms', 10)))
        return safety_ms / 1000.0

    def _restrict_to_monitor(self, x: int, y: int) -> tuple[int, int]:
        """Clamps coordinate (x, y) to the snapshotted monitor geometry, if applicable."""
        bounds = self.settings.get('monitor_bounds')
        if not bounds:
            return x, y

        x_min = bounds['x']
        x_max = bounds['x'] + bounds['width'] - 1
        y_min = bounds['y']
        y_max = bounds['y'] + bounds['height'] - 1

        rx = max(x_min, min(x, x_max))
        ry = max(y_min, min(y, y_max))
        return rx, ry

    def _get_humanization_cfg(self) -> dict:
        return self.settings.get('humanization_config', {})

    def _get_hold_duration(self, is_mouse: bool = False) -> float:
        hum = self._get_humanization_cfg()
        if hum.get('hold_time_enabled', False):
            return random_hold_duration(
                hum.get('hold_min_ms', 35),
                hum.get('hold_max_ms', 95)
            )
        return 0.0 if is_mouse else 0.02

    def _apply_delay_humanization(self, delay_sec: float, min_safety: float) -> float:
        hum = self._get_humanization_cfg()
        if hum.get('delay_jitter_enabled', False):
            pct = float(hum.get('delay_jitter_pct', 15))
            delay_sec = apply_delay_jitter(delay_sec, pct)
        return max(delay_sec, min_safety)

    def _prepare_click_target(self, x: int | None, y: int | None) -> tuple[int | None, int | None]:
        """Applies optional coordinate jitter, monitor clamping, and smooth Bezier movement."""
        hum = self._get_humanization_cfg()
        jitter_enabled = hum.get('jitter_enabled', False)
        jitter_radius = int(hum.get('jitter_radius', 5))

        if jitter_enabled and jitter_radius > 0:
            if x is None or y is None:
                x, y = WindowsInputSimulator.get_cursor_position()
            x, y = apply_coordinate_jitter(x, y, jitter_radius)
            x, y = self._restrict_to_monitor(x, y)

        if hum.get('smooth_move_enabled', False) and x is not None and y is not None:
            base_sec = max(10, int(hum.get('smooth_move_ms', 120))) / 1000.0
            move_sec = apply_delay_jitter(base_sec, 20.0)
            WindowsInputSimulator.move_cursor_smooth(x, y, duration_sec=move_sec, stop_event=self._stop_event)

        return x, y

    def _check_conditions_ready(self) -> bool:
        """
        Checks Target Window Focus and Pixel Color Trigger conditions.
        Returns True if the action is allowed to run, False if it should wait and retry.
        """
        hum = self._get_humanization_cfg()

        # 1. Target application focus check
        if hum.get('target_app_enabled', False):
            target_app = (hum.get('target_app') or '').strip()
            if target_app and not is_target_window_focused(target_app):
                if not self._waiting_for_focus:
                    self._waiting_for_focus = True
                    self.log_message.emit('warning', f"Aguardando foco no aplicativo alvo: {target_app}")
                self._sleep_interruptible(0.15)
                return False
            elif self._waiting_for_focus:
                self._waiting_for_focus = False
                self.log_message.emit('info', f"Foco retomado em: {target_app}")

        # 2. Visual pixel color trigger check
        if hum.get('pixel_trigger_enabled', False):
            px = int(hum.get('pixel_x', 0))
            py = int(hum.get('pixel_y', 0))
            target_rgb = tuple(hum.get('pixel_rgb', [255, 255, 255]))
            tolerance = int(hum.get('pixel_tolerance', 15))
            pixel_mode = hum.get('pixel_mode', 'match')  # 'match' or 'change'

            try:
                curr_rgb = get_pixel_rgb(px, py)
                matched = color_matches(curr_rgb, target_rgb, tolerance)
                condition_ok = matched if pixel_mode == 'match' else (not matched)
                if not condition_ok:
                    if not self._waiting_for_pixel:
                        self._waiting_for_pixel = True
                        self.log_message.emit('info', f"Aguardando gatilho visual no pixel ({px}, {py})...")
                    self._sleep_interruptible(0.10)
                    return False
                elif self._waiting_for_pixel:
                    self._waiting_for_pixel = False
                    self.log_message.emit('info', f"Gatilho visual acionado em ({px}, {py}).")
            except Exception as e:
                self.log_message.emit('warning', f"Falha ao ler pixel ({px}, {py}): {str(e)}")
                self._sleep_interruptible(0.20)
                return False

        return True

    def _run_mouse_loop(self):
        mouse_cfg = self.settings.get('mouse_config', {})
        button = mouse_cfg.get('button', 'left')
        action = mouse_cfg.get('action', 'click')
        location_type = mouse_cfg.get('location_type', 'current')
        coords = mouse_cfg.get('coords', (0, 0))

        min_safety = self._get_safety_limit_sec()

        while not self._stop_event.is_set():
            if self._wait_if_paused():
                break
            if not self._check_conditions_ready():
                continue

            # Get target position
            x, y = None, None
            if location_type == 'fixed':
                x, y = coords
                x, y = self._restrict_to_monitor(x, y)
            else:
                cx, cy = WindowsInputSimulator.get_cursor_position()
                rx, ry = self._restrict_to_monitor(cx, cy)
                if rx != cx or ry != cy:
                    x, y = rx, ry

            x, y = self._prepare_click_target(x, y)
            if self._stop_event.is_set():
                break

            # Execute mouse action
            try:
                hold = self._get_hold_duration(is_mouse=True)
                WindowsInputSimulator.click_mouse(button, action, x, y, hold_duration=hold)
                self._record_action(cycle_done=True)
            except Exception as e:
                self.log_message.emit('error', f"Erro no clique: {str(e)}")
                break

            # Calculate and execute delay
            delay = self._apply_delay_humanization(self._get_interval(), min_safety)
            if self._sleep_interruptible(delay):
                break

    def _run_keyboard_loop(self):
        key_cfg = self.settings.get('key_config', {})
        action_type = key_cfg.get('action_type', 'tap')
        keys_input = key_cfg.get('keys', [])  # list of key strings, or combinations

        if not keys_input:
            self.log_message.emit('warning', "Nenhuma tecla configurada para o teclado.")
            return

        min_safety = self._get_safety_limit_sec()

        while not self._stop_event.is_set():
            if self._wait_if_paused():
                break
            if not self._check_conditions_ready():
                continue

            try:
                if action_type == 'tap':
                    for key in keys_input:
                        WindowsInputSimulator.tap_key(key, duration=self._get_hold_duration(is_mouse=False))
                    self._record_action(cycle_done=True)
                elif action_type == 'press':
                    for key in keys_input:
                        WindowsInputSimulator.press_key(key)
                    self._record_action(cycle_done=True)
                elif action_type == 'release':
                    for key in keys_input:
                        WindowsInputSimulator.release_key(key)
                    self._record_action(cycle_done=True)
                elif action_type == 'combination':
                    WindowsInputSimulator.send_combination(keys_input, tap_duration=self._get_hold_duration(is_mouse=False))
                    self._record_action(cycle_done=True)
                elif action_type == 'sequence':
                    # Format of keys_input for sequence: [{"key": "ctrl+c", "delay": 500}, ...]
                    for idx_step, step in enumerate(keys_input):
                        if self._stop_event.is_set() or self._wait_if_paused():
                            break
                        if not self._check_conditions_ready():
                            break
                        key = step.get('key', '').strip()
                        delay_ms = float(step.get('delay', 100))
                        hold = self._get_hold_duration(is_mouse=False)

                        if '+' in key:
                            combo_keys = [k.strip() for k in key.split('+') if k.strip()]
                            if combo_keys:
                                WindowsInputSimulator.send_combination(combo_keys, tap_duration=hold)
                                self._record_action(cycle_done=(idx_step == len(keys_input) - 1))
                        elif key:
                            WindowsInputSimulator.tap_key(key, duration=hold)
                            self._record_action(cycle_done=(idx_step == len(keys_input) - 1))

                        step_delay = self._apply_delay_humanization(delay_ms / 1000.0, min_safety)
                        if self._sleep_interruptible(step_delay):
                            break
            except Exception as e:
                self.log_message.emit('error', f"Erro no teclado: {str(e)}")
                break

            # Normal interval delay for the loop
            delay = self._apply_delay_humanization(self._get_interval(), min_safety)
            if self._sleep_interruptible(delay):
                break

    def _run_points_loop(self):
        points_cfg = self.settings.get('points_config', {})
        points = points_cfg.get('points', [])  # list of dicts: {"x": 100, "y": 200, "delay": 500, "button": "left"}
        loop_mode = points_cfg.get('loop_mode', 'sequential') # sequential, once

        if not points:
            self.log_message.emit('warning', "Nenhum ponto de clique configurado.")
            return

        min_safety = self._get_safety_limit_sec()

        # Sequential or custom cycle points loop
        point_index = 0
        while not self._stop_event.is_set():
            if self._wait_if_paused():
                break
            if not self._check_conditions_ready():
                continue

            # Current point details
            pt = points[point_index]
            x = pt.get('x', 0)
            y = pt.get('y', 0)
            x, y = self._restrict_to_monitor(x, y)
            x, y = self._prepare_click_target(x, y)
            if self._stop_event.is_set():
                break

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

            pt_delay = self._apply_delay_humanization(pt_delay, min_safety)

            try:
                hold = self._get_hold_duration(is_mouse=True)
                WindowsInputSimulator.click_mouse(button, action, x, y, hold_duration=hold)
                is_last_pt = (point_index == len(points) - 1)
                self._record_action(cycle_done=is_last_pt)
            except Exception as e:
                self.log_message.emit('error', f"Erro no clique do ponto: {str(e)}")
                break

            # Sleep only custom delay for this point (ignore global delay completely)
            if self._sleep_interruptible(pt_delay):
                break

            # Advance index
            point_index = (point_index + 1) % len(points)
            
            if loop_mode == 'once' and point_index == 0:
                self.log_message.emit('info', "Sequência de múltiplos pontos executada uma vez.")
                break
