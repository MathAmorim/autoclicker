from PyQt6.QtCore import Qt, pyqtSignal, QPoint
from PyQt6.QtGui import QColor, QPainter, QPen, QFont, QCursor
from PyQt6.QtWidgets import QWidget

class ScreenOverlay(QWidget):
    """
    A full-screen semi-transparent overlay positioned on a specific monitor/screen
    that allows the user to pick coordinates on that screen.
    """
    coords_selected = pyqtSignal(int, int)
    cancelled = pyqtSignal()

    def __init__(self, screen, parent=None):
        super().__init__(parent)
        self.screen = screen
        
        # Configure window flags for full-screen overlay on this monitor
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        # Semi-transparent background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        
        # Store mouse position relative to this screen's local coordinates
        self.current_pos = QPoint(0, 0)
        
        # Position this overlay exactly on the specified screen
        self.setGeometry(self.screen.geometry())

    def showEvent(self, event):
        super().showEvent(event)
        # Grab current cursor position to initialize
        self.current_pos = self.mapFromGlobal(QCursor.pos())
        self.activateWindow()
        self.raise_()

    def mouseMoveEvent(self, event):
        self.current_pos = event.pos()
        self.update()  # Request repaint

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Map widget coordinates to absolute global screen coordinates
            global_pos = self.mapToGlobal(event.pos())
            self.coords_selected.emit(global_pos.x(), global_pos.y())
        elif event.button() == Qt.MouseButton.RightButton:
            self.cancelled.emit()
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.cancelled.emit()
            self.close()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 1. Fill screen with semi-transparent dark grey
        overlay_color = QColor(0, 0, 0, 120)
        painter.fillRect(self.rect(), overlay_color)

        # Draw details only if the mouse cursor is inside this screen's bounds
        # (Since there are multiple overlay windows, only the active one should draw crosshairs)
        cursor_global = QCursor.pos()
        if self.screen.geometry().contains(cursor_global):
            # 2. Draw crosshairs at current cursor position
            pen = QPen(QColor(0, 255, 255, 180)) # cyan
            pen.setWidth(1)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            
            w = self.width()
            h = self.height()
            cx = self.current_pos.x()
            cy = self.current_pos.y()
            
            # Draw horizontal and vertical lines
            painter.drawLine(0, cy, w, cy)
            painter.drawLine(cx, 0, cx, h)

            # 3. Draw coordinate tooltip box
            global_pos = self.mapToGlobal(self.current_pos)
            text = f" X: {global_pos.x()}, Y: {global_pos.y()} \n [Clique para Selecionar] \n [ESC para Cancelar] "
            
            # Determine tooltip position (offset from cursor so it is readable)
            tx = cx + 15
            ty = cy + 15
            
            # Adjust if box would go off screen
            text_width = 160
            text_height = 55
            if tx + text_width > w:
                tx = cx - text_width - 15
            if ty + text_height > h:
                ty = cy - text_height - 15

            # Draw tooltip background
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(17, 17, 27, 220)) # Dark background
            painter.drawRoundedRect(tx, ty, text_width, text_height, 4, 4)

            # Draw tooltip border
            painter.setBrush(Qt.BrushStyle.NoBrush)
            pen_border = QPen(QColor(137, 180, 250, 255)) # lavender-blue
            pen_border.setWidth(1)
            painter.setPen(pen_border)
            painter.drawRoundedRect(tx, ty, text_width, text_height, 4, 4)

            # Draw text
            painter.setPen(QColor(205, 214, 244)) # Light text
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            painter.drawText(tx, ty, text_width, text_height, Qt.AlignmentFlag.AlignCenter, text)
