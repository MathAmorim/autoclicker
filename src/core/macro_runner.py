import threading
from PyQt6.QtCore import QObject, pyqtSignal
from core.input_simulator import WindowsInputSimulator
from core.humanizer import apply_delay_jitter, random_hold_duration
from core.window_utils import is_target_window_focused


def step_delay_to_seconds(delay_val: float, unit: str) -> float:
    """Converts a macro step delay value + unit ('ms', 's', 'min') into seconds."""
    val = max(0.0, float(delay_val))
    u = (unit or "ms").strip().lower()
    if u == "s":
        return val
    if u in ("min", "m"):
        return val * 60.0
    return val * 0.001


class MacroRunner(QObject):
    """
    Executes saved keyboard macros asynchronously in background daemon threads
    with per-step delays (ms/s/min) and optional anti-detection (delay jitter + random hold time).
    """

    log_message = pyqtSignal(str, str)  # (level, message)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lock = threading.Lock()
        self._active_stops: dict[str, threading.Event] = {}

    def is_macro_running(self, macro_name: str) -> bool:
        with self._lock:
            return macro_name in self._active_stops

    def trigger_macro(
        self,
        macro: dict,
        safety_limit_ms: int = 10,
        target_app: str = "",
        repeat_while_fn=None,
    ) -> bool:
        """
        Starts executing a macro in a background thread.
        Returns False if the same macro is already running or has no steps.
        """
        name = (macro.get("name") or "Macro").strip()
        steps = macro.get("steps") or []
        if not steps:
            self.log_message.emit("warning", f"Macro '{name}' não possui teclas configuradas.")
            return False

        with self._lock:
            if name in self._active_stops:
                return False
            stop_evt = threading.Event()
            self._active_stops[name] = stop_evt

        hotkey = (macro.get("hotkey") or "-").strip()
        self.log_message.emit("info", f"Macro '{name}' acionada ({hotkey}).")

        t = threading.Thread(
            target=self._run_macro_worker,
            args=(name, macro, stop_evt, safety_limit_ms, target_app, repeat_while_fn),
            daemon=True,
        )
        t.start()
        return True

    def stop_macro(self, macro_name: str):
        with self._lock:
            evt = self._active_stops.get(macro_name)
            if evt:
                evt.set()

    def stop_all(self):
        """Signals all currently running macro threads to stop immediately."""
        with self._lock:
            for evt in self._active_stops.values():
                evt.set()

    def execute_steps_once(
        self,
        macro: dict,
        stop_event: threading.Event,
        safety_limit_ms: int = 10,
        target_app: str = "",
    ):
        """
        Runs all steps of a macro once synchronously (also callable directly from unit tests).
        """
        steps = macro.get("steps") or []
        anti_detect = bool(macro.get("anti_detect_enabled", False))
        jitter_pct = float(macro.get("delay_jitter_pct", 15))
        hold_min = int(macro.get("hold_min_ms", 35))
        hold_max = int(macro.get("hold_max_ms", 95))
        min_safety = max(1.0, float(safety_limit_ms)) / 1000.0

        for step in steps:
            if stop_event.is_set():
                return

            if target_app and not is_target_window_focused(target_app):
                name = (macro.get("name") or "Macro").strip()
                self.log_message.emit("warning", f"Macro '{name}' ignorada: aplicativo alvo '{target_app}' não está em foco.")
                return

            key = (step.get("key") or "").strip()
            delay_val = float(step.get("delay", 50))
            unit = step.get("unit", "ms")
            hold_sec = random_hold_duration(hold_min, hold_max) if anti_detect else 0.02

            if "+" in key:
                combo = [k.strip() for k in key.split("+") if k.strip()]
                if combo:
                    WindowsInputSimulator.send_combination(combo, tap_duration=hold_sec)
            elif key:
                WindowsInputSimulator.tap_key(key, duration=hold_sec)

            delay_sec = step_delay_to_seconds(delay_val, unit)
            if anti_detect and jitter_pct > 0 and delay_sec > 0:
                delay_sec = apply_delay_jitter(delay_sec, jitter_pct)
            if delay_sec > 0:
                delay_sec = max(delay_sec, min_safety)
                if stop_event.wait(delay_sec):
                    return

    def _run_macro_worker(
        self,
        name: str,
        macro: dict,
        stop_event: threading.Event,
        safety_limit_ms: int,
        target_app: str,
        repeat_while_fn,
    ):
        try:
            while not stop_event.is_set():
                self.execute_steps_once(macro, stop_event, safety_limit_ms, target_app)
                if repeat_while_fn is None or not repeat_while_fn():
                    break
        except Exception as e:
            self.log_message.emit("error", f"Erro na macro '{name}': {str(e)}")
        finally:
            with self._lock:
                self._active_stops.pop(name, None)
