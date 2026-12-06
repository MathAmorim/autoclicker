import os
import sys

# Suppress the harmless Windows QPA DPI awareness warning from Qt
os.environ["QT_LOGGING_RULES"] = "qt.qpa.window=false"

from PyQt6.QtWidgets import QApplication
from gui.main_window import MainWindow

def main():
    """Main entrance of the AutoClicker application."""
    # Create the application instance. Qt6 automatically handles Per-Monitor DPI Awareness V2 by default.
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setApplicationName("AutoClicker Pro")
    app.setApplicationVersion("1.5.0")

    # Instantiate main window maximized
    window = MainWindow()
    window.showMaximized()

    # Start event loop
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
