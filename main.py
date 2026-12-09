import sys

from PySide6.QtWidgets import QApplication
from interface.dashboard import Dashboard
from setup.first_run import FirstRunSetup, requirements_ready


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS X")
    app.setStyle("Fusion")

    # Initialize missing AI requirements before opening the dashboard.
    if not requirements_ready():
        setup_dialog = FirstRunSetup()

        if setup_dialog.exec() != FirstRunSetup.DialogCode.Accepted:
            return 0

    window = Dashboard()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
