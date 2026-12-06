import ctypes
import threading
from ctypes import wintypes
from PyQt6.QtCore import QThread, pyqtSignal
from core.input_simulator import get_vk_code

# Win32 Constants
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

# Modifiers
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

MODIFIERS_MAP = {
    "alt": MOD_ALT,
    "ctrl": MOD_CONTROL,
    "shift": MOD_SHIFT,
    "win": MOD_WIN,
    "control": MOD_CONTROL,
}

# Extra VK codes for Hold-to-Click mouse buttons
HOLD_KEY_VK_MAP = {
    "mouse_middle": 0x04,
    "mouse_x1": 0x05,
    "mouse_x2": 0x06,
}


def parse_hotkey_string(hotkey_str: str) -> tuple[list[str], int]:
    """
    Parses a human-readable hotkey string (e.g. 'F6', 'Ctrl+Shift+F7') into
    (modifier_names_list, vk_code). Raises ValueError on invalid input.
    """
    raw = (hotkey_str or "").strip()
    if not raw:
        raise ValueError("Atalho vazio.")

    parts = [p.strip().lower() for p in raw.split("+") if p.strip()]
    if not parts:
        raise ValueError(f"Atalho inválido: {hotkey_str}")

    mods = []
    key_part = parts[-1]
    for p in parts[:-1]:
        if p in MODIFIERS_MAP:
            mods.append(p)
        else:
            raise ValueError(f"Modificador desconhecido: {p}")

    if key_part in HOLD_KEY_VK_MAP:
        vk = HOLD_KEY_VK_MAP[key_part]
    else:
        vk = get_vk_code(key_part)
    return mods, vk


def resolve_hold_vk(key_str: str) -> int:
    """Resolves a key or mouse button name to its Win32 virtual key code for GetAsyncKeyState."""
    norm = (key_str or "").strip().lower()
    if norm in HOLD_KEY_VK_MAP:
        return HOLD_KEY_VK_MAP[norm]
    return get_vk_code(norm)


def is_vk_pressed(vk_code: int) -> bool:
    """Returns True if the given virtual key or mouse button is currently held down."""
    state = ctypes.windll.user32.GetAsyncKeyState(int(vk_code))
    return (state & 0x8000) != 0


class GlobalHotkeyListener(QThread):
    """
    Runs a Win32 message loop in a separate thread to register and listen for
    global system-wide hotkeys. Emits a PyQt signal when a registered hotkey is pressed.
    """
    hotkey_pressed = pyqtSignal(int)
    registration_failed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._thread_id = None
        self._started_event = threading.Event()
        self._hotkeys = {}  # {hotkey_id: (mods, vk_code, label)}
        self._next_id = 1

        self.user32 = ctypes.windll.user32
        self.kernel32 = ctypes.windll.kernel32

    def register_hotkey(self, modifier_str_list: list[str], vk_code: int, label: str = "") -> int:
        """Pre-registers a hotkey definition. Returns a unique hotkey_id."""
        mods = 0
        for mod in modifier_str_list:
            mod_lower = mod.lower().strip()
            if mod_lower in MODIFIERS_MAP:
                mods |= MODIFIERS_MAP[mod_lower]

        mods |= MOD_NOREPEAT

        hotkey_id = self._next_id
        self._next_id += 1
        self._hotkeys[hotkey_id] = (mods, vk_code, label)
        return hotkey_id

    def clear_hotkeys(self):
        """Stops the thread if running and clears all registered hotkey definitions."""
        if self.isRunning() or self._running:
            self.stop()
        self._hotkeys.clear()
        self._next_id = 1

    def reconfigure_hotkeys(self, bindings: dict[str, str]) -> dict[str, int]:
        """
        Re-registers all global hotkeys from a mapping like {'start': 'F6', 'pause': 'F7', 'stop': 'F8'}.
        Returns {action_name: hotkey_id}.
        """
        self.clear_hotkeys()
        id_map: dict[str, int] = {}
        for action_name, hk_str in bindings.items():
            try:
                mods, vk = parse_hotkey_string(hk_str)
                id_map[action_name] = self.register_hotkey(mods, vk, label=f"{action_name} ({hk_str})")
            except ValueError as e:
                self.registration_failed.emit(f"Atalho inválido para {action_name}: {e}")
        self._started_event.clear()
        self.start()
        return id_map

    def run(self):
        self._running = True
        self._thread_id = self.kernel32.GetCurrentThreadId()
        self._started_event.set()

        # Take a snapshot of hotkeys to avoid mutation races
        hotkeys_snapshot = list(self._hotkeys.items())
        registered_ids = []
        for h_id, (mods, vk, label) in hotkeys_snapshot:
            res = self.user32.RegisterHotKey(None, h_id, mods, vk)
            if res:
                registered_ids.append(h_id)
            else:
                msg_txt = f"Falha ao registrar atalho global {label or h_id} (pode estar em uso por outro app)."
                self.registration_failed.emit(msg_txt)

        msg = wintypes.MSG()
        try:
            while self._running:
                res = self.user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if res == 0 or res == -1:
                    break

                if msg.message == WM_HOTKEY:
                    hotkey_id = msg.wParam
                    self.hotkey_pressed.emit(hotkey_id)

                self.user32.TranslateMessage(ctypes.byref(msg))
                self.user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            for h_id in registered_ids:
                self.user32.UnregisterHotKey(None, h_id)
            self._running = False
            self._thread_id = None
            self._started_event.clear()

    def stop(self):
        """Stops the message loop and terminates the thread cleanly."""
        if not self.isRunning() and not self._running:
            return

        self._started_event.wait(timeout=1.0)
        self._running = False
        if self._thread_id:
            self.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self.wait(2000)
