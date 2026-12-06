import ctypes
from ctypes import wintypes
from PyQt6.QtCore import QThread, pyqtSignal

# Win32 Constants
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

# Modifiers
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

# Mapping of modifier string to Win32 modifier value
MODIFIERS_MAP = {
    "alt": MOD_ALT,
    "ctrl": MOD_CONTROL,
    "shift": MOD_SHIFT,
    "win": MOD_WIN,
    "control": MOD_CONTROL
}

class GlobalHotkeyListener(QThread):
    """
    Runs a Win32 message loop in a separate thread to register and listen for
    global system-wide hotkeys. Emits a PyQt signal when a registered hotkey is pressed.
    """
    hotkey_pressed = pyqtSignal(int)  # Emits hotkey_id when triggered

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._thread_id = None
        self._hotkeys = {}  # {hotkey_id: (modifiers, vk_code)}
        self._next_id = 1
        
        # Win32 DLLs
        self.user32 = ctypes.windll.user32
        self.kernel32 = ctypes.windll.kernel32

    def register_hotkey(self, modifier_str_list: list[str], vk_code: int) -> int:
        """
        Pre-registers a hotkey definition. Returns a unique hotkey_id.
        The actual Win32 registration must happen inside the thread's run loop.
        """
        # Parse modifiers
        mods = 0
        for mod in modifier_str_list:
            mod_lower = mod.lower().strip()
            if mod_lower in MODIFIERS_MAP:
                mods |= MODIFIERS_MAP[mod_lower]
        
        # Include MOD_NOREPEAT to prevent spamming when held down
        mods |= MOD_NOREPEAT

        hotkey_id = self._next_id
        self._next_id += 1
        self._hotkeys[hotkey_id] = (mods, vk_code)

        # If thread is already running, we notify/re-register (but typically we register before starting)
        return hotkey_id

    def clear_hotkeys(self):
        """Unregisters all hotkeys and clears the list."""
        if self._running and self._thread_id:
            # We must unregister in the same thread that registered them.
            # So if already running, we stop the thread first, clear, and restart if needed.
            self.stop()
        self._hotkeys.clear()
        self._next_id = 1

    def run(self):
        self._running = True
        self._thread_id = self.kernel32.GetCurrentThreadId()

        # Register all hotkeys in this thread's context
        registered_ids = []
        for h_id, (mods, vk) in self._hotkeys.items():
            res = self.user32.RegisterHotKey(None, h_id, mods, vk)
            if res:
                registered_ids.append(h_id)
            else:
                print(f"[HotkeyListener] Erro ao registrar hotkey ID {h_id} (mods: {mods}, vk: {vk})")

        # Win32 Message Loop
        msg = wintypes.MSG()
        try:
            # GetMessageW blocks until a message arrives
            while self._running:
                res = self.user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if res == 0 or res == -1:
                    # WM_QUIT or error
                    break
                
                if msg.message == WM_HOTKEY:
                    hotkey_id = msg.wParam
                    self.hotkey_pressed.emit(hotkey_id)
                
                self.user32.TranslateMessage(ctypes.byref(msg))
                self.user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            # Unregister hotkeys in the same thread
            for h_id in registered_ids:
                self.user32.UnregisterHotKey(None, h_id)
            self._running = False
            self._thread_id = None

    def stop(self):
        """Stops the message loop and terminates the thread cleanly."""
        if not self._running:
            return
            
        self._running = False
        if self._thread_id:
            # Post a quit message to the thread's message queue to unblock GetMessageW
            self.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self.wait()  # Wait for QThread to finish execution
