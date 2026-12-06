from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QColor, QPainter, QPen, QFont
from PyQt6.QtWidgets import QWidget, QApplication


class _ScreenPointsOverlay(QWidget):
    """Click-through transparent overlay for one screen displaying configured click points."""

    def __init__(self, screen, points: list[dict], jitter_radius: int = 0):
        super().__init__(None)
        self.screen = screen
        self.points = points
        self.jitter_radius = jitter_radius

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setGeometry(self.screen.geometry())

    def update_data(self, points: list[dict], jitter_radius: int = 0):
        self.points = points
        self.jitter_radius = jitter_radius
        self.update()

    def paintEvent(self, event):
        if not self.points:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        geom = self.screen.geometry()
        local_pts = []
        for idx, pt in enumerate(self.points):
            gx, gy = int(pt.get('x', 0)), int(pt.get('y', 0))
            lx, ly = gx - geom.x(), gy - geom.y()
            local_pts.append((idx + 1, lx, ly, pt.get('name', '-')))

        # Draw connecting dashed lines between sequential points
        if len(local_pts) > 1:
            line_pen = QPen(QColor(137, 180, 250, 150))
            line_pen.setWidth(2)
            line_pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(line_pen)
            for i in range(len(local_pts) - 1):
                _, x1, y1, _ = local_pts[i]
                _, x2, y2, _ = local_pts[i + 1]
                painter.drawLine(x1, y1, x2, y2)

        # Draw each point marker
        badge_font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        name_font = QFont("Segoe UI", 8)

        for num, lx, ly, name in local_pts:
            # Skip drawing badges far outside this screen
            if lx < -100 or ly < -100 or lx > self.width() + 100 or ly > self.height() + 100:
                continue

            # Optional jitter radius circle
            if self.jitter_radius > 0:
                j_pen = QPen(QColor(249, 226, 175, 190))
                j_pen.setWidth(1)
                j_pen.setStyle(Qt.PenStyle.DotLine)
                painter.setPen(j_pen)
                painter.setBrush(QColor(249, 226, 175, 35))
                painter.drawEllipse(QPoint(lx, ly), self.jitter_radius, self.jitter_radius)

            # Outer ring + numbered badge
            painter.setPen(QPen(QColor(205, 214, 244, 240), 2))
            painter.setBrush(QColor(30, 30, 46, 220))
            painter.drawEllipse(QPoint(lx, ly), 13, 13)

            painter.setFont(badge_font)
            painter.setPen(QColor(137, 180, 250, 255))
            painter.drawText(lx - 13, ly - 13, 26, 26, Qt.AlignmentFlag.AlignCenter, str(num))

            if name and name != "-":
                painter.setFont(name_font)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(17, 17, 27, 210))
                label_w = max(50, len(name) * 7 + 12)
                painter.drawRoundedRect(lx + 16, ly - 10, label_w, 20, 4, 4)
                painter.setPen(QColor(205, 214, 244, 240))
                painter.drawText(lx + 16, ly - 10, label_w, 20, Qt.AlignmentFlag.AlignCenter, name)


class PointsOverlayManager:
    """Manages click-through visual point overlays across all connected monitors."""

    def __init__(self):
        self._overlays: list[_ScreenPointsOverlay] = []
        self._visible = False

    def is_visible(self) -> bool:
        return self._visible

    def show_points(self, points: list[dict], jitter_radius: int = 0):
        self.hide()
        self._visible = True
        for screen in QApplication.screens():
            ov = _ScreenPointsOverlay(screen, points, jitter_radius)
            ov.show()
            self._overlays.append(ov)

    def refresh(self, points: list[dict], jitter_radius: int = 0):
        if not self._visible:
            return
        for ov in self._overlays:
            ov.update_data(points, jitter_radius)

    def hide(self):
        self._visible = False
        for ov in self._overlays:
            ov.close()
        self._overlays.clear()
