from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QPushButton


# Mapping from Qt.Key constants to key names recognized by core.input_simulator.VK_MAP
QT_KEY_NAME_MAP = {
    Qt.Key.Key_Backspace: "backspace",
    Qt.Key.Key_Tab: "tab",
    Qt.Key.Key_Return: "enter",
    Qt.Key.Key_Enter: "enter",
    Qt.Key.Key_Pause: "pause",
    Qt.Key.Key_CapsLock: "caps_lock",
    Qt.Key.Key_Escape: "esc",
    Qt.Key.Key_Space: "space",
    Qt.Key.Key_PageUp: "page_up",
    Qt.Key.Key_PageDown: "page_down",
    Qt.Key.Key_End: "end",
    Qt.Key.Key_Home: "home",
    Qt.Key.Key_Left: "left",
    Qt.Key.Key_Up: "up",
    Qt.Key.Key_Right: "right",
    Qt.Key.Key_Down: "down",
    Qt.Key.Key_Print: "print_screen",
    Qt.Key.Key_Insert: "insert",
    Qt.Key.Key_Delete: "delete",
    Qt.Key.Key_NumLock: "num_lock",
    Qt.Key.Key_ScrollLock: "scroll_lock",
    Qt.Key.Key_F1: "F1",
    Qt.Key.Key_F2: "F2",
    Qt.Key.Key_F3: "F3",
    Qt.Key.Key_F4: "F4",
    Qt.Key.Key_F5: "F5",
    Qt.Key.Key_F6: "F6",
    Qt.Key.Key_F7: "F7",
    Qt.Key.Key_F8: "F8",
    Qt.Key.Key_F9: "F9",
    Qt.Key.Key_F10: "F10",
    Qt.Key.Key_F11: "F11",
    Qt.Key.Key_F12: "F12",
}

MODIFIER_KEYS = {
    Qt.Key.Key_Control,
    Qt.Key.Key_Shift,
    Qt.Key.Key_Alt,
    Qt.Key.Key_AltGr,
    Qt.Key.Key_Meta,
}


def qt_key_event_to_string(key: int, modifiers: Qt.KeyboardModifier, text: str = "") -> str | None:
    """
    Converts a Qt key press (key + modifiers) into a normalized key/combination string
    compatible with core.input_simulator and core.hotkey_listener.
    Returns None if only a modifier key was pressed.
    """
    if key in MODIFIER_KEYS:
        return None

    key_name = QT_KEY_NAME_MAP.get(key)
    if key_name is None:
        if Qt.Key.Key_A <= key <= Qt.Key.Key_Z:
            key_name = chr(ord("a") + (key - Qt.Key.Key_A))
        elif Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
            key_name = chr(ord("0") + (key - Qt.Key.Key_0))
        elif text and len(text.strip()) == 1 and text.isprintable():
            key_name = text.strip().lower()
        else:
            return None

    parts: list[str] = []
    if modifiers & Qt.KeyboardModifier.ControlModifier:
        parts.append("Ctrl")
    if modifiers & Qt.KeyboardModifier.AltModifier:
        parts.append("Alt")
    if modifiers & Qt.KeyboardModifier.ShiftModifier:
        parts.append("Shift")

    parts.append(key_name)
    return "+".join(parts)


class _CaptureLineEdit(QLineEdit):
    """QLineEdit that captures key presses (and optional mouse extra buttons) when armed."""

    captured = pyqtSignal(str)
    capture_cancelled = pyqtSignal()

    def __init__(self, allow_mouse_buttons: bool = False, parent=None):
        super().__init__(parent)
        self.allow_mouse_buttons = allow_mouse_buttons
        self._capturing = False
        self._previous_text = ""

    def start_capture(self):
        self._previous_text = self.text()
        self._capturing = True
        self.setReadOnly(True)
        self.setText("Pressione a tecla...")
        self.setStyleSheet("border: 1px solid #a6e3a1; color: #a6e3a1; font-weight: bold;")
        self.setFocus()

    def stop_capture(self, restore_previous: bool = False):
        if not self._capturing:
            return
        self._capturing = False
        self.setReadOnly(False)
        self.setStyleSheet("")
        if restore_previous:
            self.setText(self._previous_text)

    def is_capturing(self) -> bool:
        return self._capturing

    def keyPressEvent(self, event):
        if not self._capturing:
            super().keyPressEvent(event)
            return

        key = event.key()
        mods = event.modifiers()
        if key == Qt.Key.Key_Escape and mods == Qt.KeyboardModifier.NoModifier:
            self.stop_capture(restore_previous=True)
            self.capture_cancelled.emit()
            event.accept()
            return

        parsed = qt_key_event_to_string(key, mods, event.text())
        if parsed:
            self.stop_capture(restore_previous=False)
            self.setText(parsed)
            self.captured.emit(parsed)
        event.accept()

    def mousePressEvent(self, event):
        if self._capturing and self.allow_mouse_buttons:
            btn = event.button()
            mouse_map = {
                Qt.MouseButton.XButton1: "mouse_x1",
                Qt.MouseButton.XButton2: "mouse_x2",
                Qt.MouseButton.MiddleButton: "mouse_middle",
            }
            if btn in mouse_map:
                val = mouse_map[btn]
                self.stop_capture(restore_previous=False)
                self.setText(val)
                self.captured.emit(val)
                event.accept()
                return
        super().mousePressEvent(event)

    def focusOutEvent(self, event):
        if self._capturing:
            self.stop_capture(restore_previous=True)
            self.capture_cancelled.emit()
        super().focusOutEvent(event)


class KeyCaptureInput(QWidget):
    """Composite input with a line edit and a 'Capturar' button to record keys by pressing them."""

    key_captured = pyqtSignal(str)

    def __init__(self, placeholder: str = "", allow_mouse_buttons: bool = False, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.edit = _CaptureLineEdit(allow_mouse_buttons=allow_mouse_buttons, parent=self)
        self.edit.setPlaceholderText(placeholder)

        self.btn_capture = QPushButton("Capturar", self)
        self.btn_capture.setCheckable(True)
        self.btn_capture.setToolTip(
            "Clique e pressione a tecla ou combinação desejada (ESC cancela)."
        )
        self.btn_capture.setStyleSheet("padding: 4px 8px;")

        layout.addWidget(self.edit, 1)
        layout.addWidget(self.btn_capture)

        self.btn_capture.toggled.connect(self._on_toggle)
        self.edit.captured.connect(self._on_captured)
        self.edit.capture_cancelled.connect(self._on_cancelled)

    def _on_toggle(self, checked: bool):
        if checked:
            self.btn_capture.setText("Pressione...")
            self.edit.start_capture()
        else:
            self.btn_capture.setText("Capturar")
            self.edit.stop_capture(restore_previous=True)

    def _on_captured(self, value: str):
        self.btn_capture.blockSignals(True)
        self.btn_capture.setChecked(False)
        self.btn_capture.setText("Capturar")
        self.btn_capture.blockSignals(False)
        self.key_captured.emit(value)

    def _on_cancelled(self):
        self.btn_capture.blockSignals(True)
        self.btn_capture.setChecked(False)
        self.btn_capture.setText("Capturar")
        self.btn_capture.blockSignals(False)

    def text(self) -> str:
        if self.edit.is_capturing():
            return self.edit._previous_text
        return self.edit.text()

    def setText(self, value: str):
        self.edit.stop_capture(restore_previous=False)
        self.btn_capture.blockSignals(True)
        self.btn_capture.setChecked(False)
        self.btn_capture.setText("Capturar")
        self.btn_capture.blockSignals(False)
        self.edit.setText(value)

    def clear(self):
        self.setText("")

    def setFocus(self):
        self.edit.setFocus()
