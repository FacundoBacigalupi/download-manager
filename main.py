import sys

try:
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QFont
except ImportError:
    print("PySide6 not found. Install dependencies with:")
    print("    pip install -r requirements.txt")
    sys.exit(1)

from src.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Download Manager")
    app.setStyle("Fusion")

    font = QFont("Segoe UI", 9)
    app.setFont(font)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
