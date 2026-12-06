import ctypes
import os
from ctypes import wintypes

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
gdi32 = ctypes.windll.gdi32

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def _get_process_name_from_hwnd(hwnd: int) -> str:
    """Returns the executable filename (e.g. 'notepad.exe') for a window handle, or ''."""
    if not hwnd:
        return ""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return ""

    h_proc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not h_proc:
        return ""
    try:
        buf_size = wintypes.DWORD(512)
        buf = ctypes.create_unicode_buffer(512)
        if kernel32.QueryFullProcessImageNameW(h_proc, 0, buf, ctypes.byref(buf_size)):
            return os.path.basename(buf.value)
        return ""
    finally:
        kernel32.CloseHandle(h_proc)


def _get_window_title(hwnd: int) -> str:
    """Returns the title text of a Win32 window."""
    if not hwnd:
        return ""
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value.strip()


def get_foreground_window_info() -> dict:
    """Returns {'hwnd', 'title', 'process_name'} for the currently active Windows foreground window."""
    hwnd = user32.GetForegroundWindow()
    return {
        "hwnd": hwnd,
        "title": _get_window_title(hwnd),
        "process_name": _get_process_name_from_hwnd(hwnd),
    }


def list_open_windows() -> list[dict]:
    """Lists visible top-level windows with a title and process name."""
    results: list[dict] = []
    seen_processes: set[tuple[str, str]] = set()

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _callback(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            title = _get_window_title(hwnd)
            if title:
                proc = _get_process_name_from_hwnd(hwnd)
                key = (proc.lower(), title.lower())
                if proc and key not in seen_processes:
                    seen_processes.add(key)
                    results.append({
                        "hwnd": hwnd,
                        "title": title,
                        "process_name": proc,
                    })
        return True

    user32.EnumWindows(WNDENUMPROC(_callback), 0)
    results.sort(key=lambda w: (w["process_name"].lower(), w["title"].lower()))
    return results


def is_target_window_focused(target: str) -> bool:
    """
    Returns True if the current foreground window matches the target string
    (case-insensitive match against process_name like 'notepad.exe' or substring of window title).
    """
    target_norm = (target or "").strip().lower()
    if not target_norm:
        return True

    info = get_foreground_window_info()
    proc = (info.get("process_name") or "").lower()
    title = (info.get("title") or "").lower()

    if proc and (proc == target_norm or os.path.splitext(proc)[0] == target_norm):
        return True
    if title and target_norm in title:
        return True
    return False


def get_pixel_rgb(x: int, y: int) -> tuple[int, int, int]:
    """Reads the (R, G, B) color of the screen pixel at absolute coordinates (x, y)."""
    hdc = user32.GetDC(0)
    if not hdc:
        raise RuntimeError("Não foi possível obter o contexto gráfico (DC) da tela.")
    try:
        colorref = gdi32.GetPixel(hdc, int(x), int(y))
        if colorref == 0xFFFFFFFF:
            raise ValueError(f"Coordenada ({x}, {y}) fora dos limites da tela.")
        r = colorref & 0xFF
        g = (colorref >> 8) & 0xFF
        b = (colorref >> 16) & 0xFF
        return (r, g, b)
    finally:
        user32.ReleaseDC(0, hdc)


def color_matches(
    rgb1: tuple[int, int, int],
    rgb2: tuple[int, int, int],
    tolerance: int = 15,
) -> bool:
    """Returns True if each RGB channel of rgb1 is within +/- tolerance of rgb2."""
    tol = max(0, int(tolerance))
    return (
        abs(int(rgb1[0]) - int(rgb2[0])) <= tol
        and abs(int(rgb1[1]) - int(rgb2[1])) <= tol
        and abs(int(rgb1[2]) - int(rgb2[2])) <= tol
    )
