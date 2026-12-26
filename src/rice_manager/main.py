"""Application entry point and initial profile-browser window."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QListWidget,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Hyprland Rice Manager")
        self.resize(980, 640)

        title = QLabel("Rice Library")
        title.setObjectName("title")
        subtitle = QLabel("Your Hyprland setups, organized in one place.")
        subtitle.setObjectName("subtitle")

        self.profiles = QListWidget()
        self.profiles.addItem("No profiles imported yet")
        self.profiles.setEnabled(False)

        import_button = QPushButton("Import a rice")
        import_button.setEnabled(False)
        import_button.setToolTip("Profile importing is coming in the next milestone.")

        note = QLabel(
            "Early preview — this version does not modify your desktop configuration."
        )
        note.setWordWrap(True)
        note.setObjectName("note")

        layout = QVBoxLayout()
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(14)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(12)
        layout.addWidget(self.profiles, 1)
        layout.addWidget(import_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(note)

        root = QWidget()
        root.setLayout(layout)
        self.setCentralWidget(root)
        self.setStyleSheet(
            "QMainWindow, QWidget { background: #11131b; color: #e6e8f0; }"
            "QLabel#title { font-size: 28px; font-weight: 700; color: #d9d8ef; }"
            "QLabel#subtitle, QLabel#note { color: #a6a8ba; }"
            "QListWidget { background: #191c28; border: 1px solid #303449;"
            " border-radius: 10px; padding: 12px; }"
            "QPushButton { background: #34334d; border: 0; border-radius: 8px;"
            " padding: 10px 16px; color: #f2efff; }"
        )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Hyprland Rice Manager")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
