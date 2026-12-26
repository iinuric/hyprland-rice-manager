"""Application entry point and rice library window."""

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QInputDialog,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from rice_manager.profile_store import ProfileError, import_profile, list_profiles
from rice_manager.github_import import import_github_profile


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
        self.profiles.currentItemChanged.connect(self.show_profile_details)

        self.details = QLabel("Select a profile to see its details.")
        self.details.setWordWrap(True)
        self.details.setObjectName("details")

        import_button = QPushButton("Import a rice")
        import_button.clicked.connect(self.import_rice)

        github_button = QPushButton("Import from GitHub")
        github_button.clicked.connect(self.import_from_github)

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh_profiles)

        buttons = QHBoxLayout()
        buttons.addWidget(import_button)
        buttons.addWidget(github_button)
        buttons.addWidget(refresh_button)
        buttons.addStretch()

        note = QLabel(
            "Imported files are stored locally. Nothing is applied to your desktop."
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
        layout.addWidget(self.details)
        layout.addLayout(buttons)
        layout.addWidget(note)

        root = QWidget()
        root.setLayout(layout)
        self.setCentralWidget(root)
        self.setStyleSheet(
            "QMainWindow, QWidget { background: #11131b; color: #e6e8f0; }"
            "QLabel#title { font-size: 28px; font-weight: 700; color: #d9d8ef; }"
            "QLabel#subtitle, QLabel#note { color: #a6a8ba; }"
            "QLabel#details { color: #c8c9d8; padding: 8px 2px; }"
            "QListWidget { background: #191c28; border: 1px solid #303449;"
            " border-radius: 10px; padding: 12px; }"
            "QListWidget::item { padding: 9px; border-radius: 6px; }"
            "QListWidget::item:selected { background: #34334d; }"
            "QPushButton { background: #34334d; border: 0; border-radius: 8px;"
            " padding: 10px 16px; color: #f2efff; }"
            "QPushButton:hover { background: #454361; }"
        )
        self.refresh_profiles()

    def refresh_profiles(self) -> None:
        self.profiles.clear()
        for profile in list_profiles():
            item = QListWidgetItem(str(profile["name"]))
            item.setData(Qt.ItemDataRole.UserRole, profile)
            self.profiles.addItem(item)
        if self.profiles.count() == 0:
            self.profiles.addItem("No profiles imported yet")
            self.profiles.setEnabled(False)
            self.details.setText("Choose “Import a rice” to add a local folder.")
        else:
            self.profiles.setEnabled(True)
            self.profiles.setCurrentRow(0)

    def show_profile_details(self, current: QListWidgetItem | None, _previous=None) -> None:
        if current is None:
            return
        profile = current.data(Qt.ItemDataRole.UserRole)
        if not profile:
            return
        self.details.setText(
            f"Files: {profile['file_count']}    "
            f"Imported: {profile['imported_at']}\n"
            f"Location: {profile['folder']}"
        )

    def import_from_github(self) -> None:
        url, accepted = QInputDialog.getText(
            self,
            "Import from GitHub",
            "Public repository URL (optionally include /tree/branch):",
        )
        if not accepted or not url.strip():
            return
        try:
            imported = import_github_profile(url)
        except (ProfileError, OSError) as error:
            QMessageBox.warning(self, "GitHub import failed", str(error))
            return
        self.refresh_profiles()
        QMessageBox.information(
            self, "Rice imported", f"GitHub repository saved to:\\n{imported}"
        )

    def import_rice(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Choose a rice folder", str(Path.home())
        )
        if not folder:
            return
        try:
            imported = import_profile(folder)
        except (ProfileError, OSError) as error:
            QMessageBox.warning(self, "Import failed", str(error))
            return
        self.refresh_profiles()
        QMessageBox.information(
            self, "Rice imported", f"Profile saved to:\n{imported}"
        )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Hyprland Rice Manager")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
