"""Entry point for the RealChess desktop application."""

import sys

from PySide6.QtWidgets import QApplication

from src.app import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("RealChess")
    app.setStyle("Fusion")  # same look on every Windows version
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
