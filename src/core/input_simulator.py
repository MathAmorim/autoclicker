import ctypes
import time
from ctypes import wintypes

# Win32 Constants
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

# Mouse flags
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_XDOWN = 0x0080
MOUSEEVENTF_XUP = 0x0100
MOUSEEVENTF_ABSOLUTE = 0x8000

# Keyboard flags
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

# Mouse XButtons
XBUTTON1 = 0x0001
XBUTTON2 = 0x0002

# Ctypes Structures for Win32 SendInput
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))
    ]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))
    ]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_short),
        ("wParamH", ctypes.c_ushort)
    ]

class U(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT)
    ]

class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("ii", U)
    ]

# Mapping virtual key codes (VK) for common keys
VK_MAP = {
    'backspace': 0x08,
    'tab': 0x09,
    'clear': 0x0C,
    'enter': 0x0D,
    'shift': 0x10,
    'ctrl': 0x11,
    'alt': 0x12,
    'pause': 0x13,
    'caps_lock': 0x14,
    'esc': 0x1B,
    'space': 0x20,
    'page_up': 0x21,
    'page_down': 0x22,
    'end': 0x23,
    'home': 0x24,
    'left': 0x25,
    'up': 0x26,
    'right': 0x27,
    'down': 0x28,
    'select': 0x29,
    'print': 0x2A,
    'execute': 0x2B,
    'print_screen': 0x2C,
    'insert': 0x2D,
    'delete': 0x2E,
    'help': 0x2F,
    '0': 0x30, '1': 0x31, '2': 0x32, '3': 0x33, '4': 0x34,
    '5': 0x35, '6': 0x36, '7': 0x37, '8': 0x38, '9': 0x39,
    'a': 0x41, 'b': 0x42, 'c': 0x43, 'd': 0x44, 'e': 0x45,
    'f': 0x46, 'g': 0x47, 'h': 0x48, 'i': 0x49, 'j': 0x4A,
    'k': 0x4B, 'l': 0x4C, 'm': 0x4D, 'n': 0x4E, 'o': 0x4F,
    'p': 0x50, 'q': 0x51, 'r': 0x52, 's': 0x53, 't': 0x54,
    'u': 0x55, 'v': 0x56, 'w': 0x57, 'x': 0x58, 'y': 0x59,
    'z': 0x5A,
    'numpad_0': 0x60, 'numpad_1': 0x61, 'numpad_2': 0x62, 'numpad_3': 0x63,
    'numpad_4': 0x64, 'numpad_5': 0x65, 'numpad_6': 0x66, 'numpad_7': 0x67,
    'numpad_8': 0x68, 'numpad_9': 0x69,
    'multiply_key': 0x6A, 'add_key': 0x6B, 'separator_key': 0x6C,
    'subtract_key': 0x6D, 'decimal_key': 0x6E, 'divide_key': 0x6F,
    'f1': 0x70, 'f2': 0x71, 'f3': 0x72, 'f4': 0x73, 'f5': 0x74,
    'f6': 0x75, 'f7': 0x76, 'f8': 0x77, 'f9': 0x78, 'f10': 0x79,
    'f11': 0x7A, 'f12': 0x7B,
    'num_lock': 0x90,
    'scroll_lock': 0x91,
    'left_shift': 0xA0, 'right_shift': 0xA1,
    'left_control': 0xA2, 'right_control': 0xA3,
    'left_menu': 0xA4, 'right_menu': 0xA5
}

def get_vk_code(key_name: str) -> int:
    """Returns the virtual key code for a given key string (case-insensitive)."""
    normalized = key_name.lower().strip()
    # Check map
    if normalized in VK_MAP:
        return VK_MAP[normalized]
    # Check single character conversion
    if len(normalized) == 1:
        res = ctypes.windll.user32.VkKeyScanW(ord(normalized))
        if res != -1:
            return res & 0xFF
    raise ValueError(f"Tecla desconhecida: {key_name}")

def get_scan_code(vk_code: int) -> int:
    """Translates a virtual-key code into a scan code."""
    res = ctypes.windll.user32.MapVirtualKeyW(vk_code, 0)
    return res

class WindowsInputSimulator:
    """Simulates physical mouse and keyboard inputs on Windows using ctypes and SendInput."""

    @staticmethod
    def set_cursor_position(x: int, y: int):
        """Instantly moves mouse cursor to pixel coordinates (x, y) across all monitors."""
        # 1. Direct positioning
        ctypes.windll.user32.SetCursorPos(x, y)
        
        # 2. Virtual Desktop SendInput positioning (ensures event queue synchronizes coordinate)
        SM_XVIRTUALSCREEN = 76
        SM_YVIRTUALSCREEN = 77
        SM_CXVIRTUALSCREEN = 78
        SM_CYVIRTUALSCREEN = 79
        
        vx = ctypes.windll.user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
        vy = ctypes.windll.user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
        vw = ctypes.windll.user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        vh = ctypes.windll.user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
        
        if vw > 0 and vh > 0:
            dx = int((x - vx) * 65536 / vw)
            dy = int((y - vy) * 65536 / vh)
            
            mi = MOUSEINPUT(
                dx=dx,
                dy=dy,
                mouseData=0,
                dwFlags=MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | 0x4000, # 0x4000 is MOUSEEVENTF_VIRTUALDESK
                time=0,
                dwExtraInfo=None
            )
            inp = INPUT(type=INPUT_MOUSE, ii=U(mi=mi))
            
            n_inputs = 1
            input_array = (INPUT * n_inputs)(inp)
            ctypes.windll.user32.SendInput(n_inputs, ctypes.byref(input_array), ctypes.sizeof(INPUT))

    @staticmethod
    def get_cursor_position() -> tuple[int, int]:
        """Returns the current mouse cursor position (x, y)."""
        point = wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
        return point.x, point.y

    @staticmethod
    def _send_input(inputs_list):
        """Sends an array of INPUT structures to SendInput."""
        n_inputs = len(inputs_list)
        input_array = (INPUT * n_inputs)(*inputs_list)
        ctypes.windll.user32.SendInput(n_inputs, ctypes.byref(input_array), ctypes.sizeof(INPUT))

    @classmethod
    def mouse_event(cls, flags: int, data: int = 0, dx: int = 0, dy: int = 0):
        """Helper to send a single mouse event."""
        mi = MOUSEINPUT(
            dx=dx,
            dy=dy,
            mouseData=data,
            dwFlags=flags,
            time=0,
            dwExtraInfo=None
        )
        inp = INPUT(type=INPUT_MOUSE, ii=U(mi=mi))
        cls._send_input([inp])

    @classmethod
    def move_cursor_smooth(cls, target_x: int, target_y: int, duration_sec: float = 0.12, stop_event=None):
        """Moves the cursor smoothly along a Bezier curve to (target_x, target_y)."""
        from core.humanizer import generate_bezier_path

        start_x, start_y = cls.get_cursor_position()
        duration = max(0.01, float(duration_sec))
        steps = max(5, min(40, int(duration / 0.008)))
        path = generate_bezier_path(start_x, start_y, int(target_x), int(target_y), steps=steps)

        step_sleep = duration / len(path)
        for px, py in path:
            if stop_event is not None and stop_event.is_set():
                return
            cls.set_cursor_position(px, py)
            if stop_event is not None:
                if stop_event.wait(step_sleep):
                    return
            else:
                time.sleep(step_sleep)

    @classmethod
    def click_mouse(cls, button: str, action: str, x: int = None, y: int = None, hold_duration: float = 0.0):
        """
        Simulates a mouse click.
        button: 'left', 'right', 'middle', 'x1', 'x2'
        action: 'click', 'double_click', 'press', 'release'
        hold_duration: optional seconds to hold the button between down and up (humanization).
        """
        # Map button to flags
        down_flag = 0
        up_flag = 0
        data = 0

        btn = button.lower().strip()
        if btn == 'left':
            down_flag = MOUSEEVENTF_LEFTDOWN
            up_flag = MOUSEEVENTF_LEFTUP
        elif btn == 'right':
            down_flag = MOUSEEVENTF_RIGHTDOWN
            up_flag = MOUSEEVENTF_RIGHTUP
        elif btn == 'middle':
            down_flag = MOUSEEVENTF_MIDDLEDOWN
            up_flag = MOUSEEVENTF_MIDDLEUP
        elif btn == 'x1':
            down_flag = MOUSEEVENTF_XDOWN
            up_flag = MOUSEEVENTF_XUP
            data = XBUTTON1
        elif btn == 'x2':
            down_flag = MOUSEEVENTF_XDOWN
            up_flag = MOUSEEVENTF_XUP
            data = XBUTTON2
        else:
            raise ValueError(f"Botão do mouse desconhecido: {button}")

        inputs_list = []

        # If coordinates are provided, move cursor first using both SetCursorPos and virtual desktop coordinates
        if x is not None and y is not None:
            # Physically place the cursor
            ctypes.windll.user32.SetCursorPos(x, y)
            
            # Send movement event to Windows event queue
            SM_XVIRTUALSCREEN = 76
            SM_YVIRTUALSCREEN = 77
            SM_CXVIRTUALSCREEN = 78
            SM_CYVIRTUALSCREEN = 79
            
            vx = ctypes.windll.user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
            vy = ctypes.windll.user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
            vw = ctypes.windll.user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
            vh = ctypes.windll.user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
            
            if vw > 0 and vh > 0:
                dx = int((x - vx) * 65536 / vw)
                dy = int((y - vy) * 65536 / vh)
                
                mi_move = MOUSEINPUT(
                    dx=dx,
                    dy=dy,
                    mouseData=0,
                    dwFlags=MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | 0x4000, # MOUSEEVENTF_VIRTUALDESK
                    time=0,
                    dwExtraInfo=None
                )
                inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_move)))
                
            time.sleep(0.005)  # brief delay to synchronize click coordinate

        # Execute actions
        act = action.lower().strip()
        if act == 'press':
            mi_down = MOUSEINPUT(dx=0, dy=0, mouseData=data, dwFlags=down_flag, time=0, dwExtraInfo=None)
            inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_down)))
            cls._send_input(inputs_list)
        elif act == 'release':
            mi_up = MOUSEINPUT(dx=0, dy=0, mouseData=data, dwFlags=up_flag, time=0, dwExtraInfo=None)
            inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_up)))
            cls._send_input(inputs_list)
        elif act == 'click':
            mi_down = MOUSEINPUT(dx=0, dy=0, mouseData=data, dwFlags=down_flag, time=0, dwExtraInfo=None)
            mi_up = MOUSEINPUT(dx=0, dy=0, mouseData=data, dwFlags=up_flag, time=0, dwExtraInfo=None)
            if hold_duration and hold_duration > 0:
                inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_down)))
                cls._send_input(inputs_list)
                time.sleep(hold_duration)
                cls._send_input([INPUT(type=INPUT_MOUSE, ii=U(mi=mi_up))])
            else:
                inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_down)))
                inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_up)))
                cls._send_input(inputs_list)
        elif act == 'double_click':
            mi_down = MOUSEINPUT(dx=0, dy=0, mouseData=data, dwFlags=down_flag, time=0, dwExtraInfo=None)
            mi_up = MOUSEINPUT(dx=0, dy=0, mouseData=data, dwFlags=up_flag, time=0, dwExtraInfo=None)

            # Send first click
            if hold_duration and hold_duration > 0:
                inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_down)))
                cls._send_input(inputs_list)
                time.sleep(hold_duration)
                cls._send_input([INPUT(type=INPUT_MOUSE, ii=U(mi=mi_up))])
            else:
                inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_down)))
                inputs_list.append(INPUT(type=INPUT_MOUSE, ii=U(mi=mi_up)))
                cls._send_input(inputs_list)

            time.sleep(0.05)

            # Send second click
            if hold_duration and hold_duration > 0:
                cls._send_input([INPUT(type=INPUT_MOUSE, ii=U(mi=mi_down))])
                time.sleep(hold_duration)
                cls._send_input([INPUT(type=INPUT_MOUSE, ii=U(mi=mi_up))])
            else:
                inputs_list2 = [
                    INPUT(type=INPUT_MOUSE, ii=U(mi=mi_down)),
                    INPUT(type=INPUT_MOUSE, ii=U(mi=mi_up))
                ]
                cls._send_input(inputs_list2)

    @classmethod
    def key_event(cls, vk_code: int, flags: int = 0):
        """Helper to send a single keyboard key event using scan codes for maximum compatibility."""
        scan_code = get_scan_code(vk_code)
        ki = KEYBDINPUT(
            wVk=vk_code,
            wScan=scan_code,
            dwFlags=flags | KEYEVENTF_SCANCODE,
            time=0,
            dwExtraInfo=None
        )
        # If scan code is 0, fallback to virtual key only
        if scan_code == 0:
            ki.dwFlags = flags
        inp = INPUT(type=INPUT_KEYBOARD, ii=U(ki=ki))
        cls._send_input([inp])

    @classmethod
    def press_key(cls, key_name: str):
        """Simulates holding a key down."""
        vk = get_vk_code(key_name)
        cls.key_event(vk, 0)

    @classmethod
    def release_key(cls, key_name: str):
        """Simulates releasing a key."""
        vk = get_vk_code(key_name)
        cls.key_event(vk, KEYEVENTF_KEYUP)

    @classmethod
    def tap_key(cls, key_name: str, duration: float = 0.02):
        """Presses and releases a key with a small delay."""
        vk = get_vk_code(key_name)
        cls.key_event(vk, 0)
        time.sleep(duration)
        cls.key_event(vk, KEYEVENTF_KEYUP)

    @classmethod
    def send_combination(cls, keys: list[str], tap_duration: float = 0.02):
        """
        Sends a combination of keys (e.g. ['ctrl', 'c']).
        They are pressed in order, and then released in reverse order.
        """
        vk_codes = [get_vk_code(k) for k in keys]
        
        # Press all keys in sequence
        for vk in vk_codes:
            cls.key_event(vk, 0)
            time.sleep(0.005)
            
        time.sleep(tap_duration)
        
        # Release all keys in reverse order
        for vk in reversed(vk_codes):
            cls.key_event(vk, KEYEVENTF_KEYUP)
            time.sleep(0.005)
