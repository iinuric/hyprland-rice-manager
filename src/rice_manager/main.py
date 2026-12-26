"""Application entry point and rice library window."""

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from rice_manager.apply_manager import ApplyError, apply_profile, preview_apply
from rice_manager.backups import (
    BackupError,
    create_backup,
    list_backups,
    restore_backup,
)
from rice_manager.dependency_checker import check_dependencies
from rice_manager.github_import import import_github_profile
from rice_manager.live_wallpaper import (
    LiveWallpaperError,
    live_wallpaper_running,
    start_live_wallpaper,
    stop_live_wallpaper,
)
from rice_manager.profile_preview import inspect_profile
from rice_manager.profile_store import ProfileError, import_profile, list_profiles
from rice_manager.wallpaper_library import WallpaperError, save_wallpaper_asset


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Hyprland Rice Manager")
        self.resize(1100, 720)
        self.current_profile: Path | None = None
        self.preview_images: list[Path] = []
        self.live_wallpaper_process = None

        title = QLabel("Rice Library")
        title.setObjectName("title")
        subtitle = QLabel("Your Hyprland setups, organized in one place.")
        subtitle.setObjectName("subtitle")

        self.profiles = QListWidget()
        self.profiles.currentItemChanged.connect(self.show_profile_details)

        self.details = QLabel("Select a profile to inspect its contents.")
        self.details.setWordWrap(True)
        self.details.setObjectName("details")

        self.assets = QListWidget()
        self.assets.currentItemChanged.connect(self.show_image_preview)
        self.assets.setMinimumWidth(230)
        self.save_wallpaper_button = QPushButton("Save selected wallpaper")
        self.save_wallpaper_button.setEnabled(False)
        self.save_wallpaper_button.clicked.connect(self.save_selected_wallpaper)
        self.play_live_button = QPushButton("Play live wallpaper")
        self.play_live_button.setEnabled(False)
        self.play_live_button.clicked.connect(self.play_selected_live_wallpaper)
        self.stop_live_button = QPushButton("Stop live wallpaper")
        self.stop_live_button.setEnabled(False)
        self.stop_live_button.clicked.connect(self.stop_current_live_wallpaper)

        self.image_preview = QLabel("Select a wallpaper or image to preview.")
        self.image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview.setMinimumSize(300, 220)
        self.image_preview.setObjectName("imagePreview")
        self.image_preview.setWordWrap(True)

        preview_column = QVBoxLayout()
        preview_heading = QLabel("Wallpaper & image preview")
        preview_heading.setObjectName("sectionTitle")
        preview_column.addWidget(preview_heading)
        preview_column.addWidget(self.image_preview, 1)
        preview_column.addWidget(self.save_wallpaper_button)
        preview_column.addWidget(self.play_live_button)
        preview_column.addWidget(self.stop_live_button)

        preview_widget = QWidget()
        preview_widget.setLayout(preview_column)

        asset_splitter = QSplitter(Qt.Orientation.Horizontal)
        asset_splitter.addWidget(self.assets)
        asset_splitter.addWidget(preview_widget)
        asset_splitter.setStretchFactor(0, 1)
        asset_splitter.setStretchFactor(1, 2)

        left_column = QVBoxLayout()
        library_heading = QLabel("Profiles")
        library_heading.setObjectName("sectionTitle")
        left_column.addWidget(library_heading)
        left_column.addWidget(self.profiles, 1)
        left_widget = QWidget()
        left_widget.setLayout(left_column)

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.addWidget(left_widget)
        main_splitter.addWidget(asset_splitter)
        main_splitter.setStretchFactor(0, 1)
        main_splitter.setStretchFactor(1, 3)

        import_button = QPushButton("Import a rice")
        import_button.clicked.connect(self.import_rice)
        github_button = QPushButton("Import from GitHub")
        github_button.clicked.connect(self.import_from_github)
        dependency_button = QPushButton("Check dependencies")
        dependency_button.clicked.connect(self.show_dependencies)
        backup_button = QPushButton("Back up current setup")
        backup_button.clicked.connect(self.back_up_setup)
        restore_button = QPushButton("Restore backup")
        restore_button.clicked.connect(self.restore_setup)
        apply_button = QPushButton("Preview & apply")
        apply_button.clicked.connect(self.preview_and_apply)
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh_profiles)

        buttons = QHBoxLayout()
        buttons.addWidget(import_button)
        buttons.addWidget(github_button)
        buttons.addWidget(dependency_button)
        buttons.addWidget(backup_button)
        buttons.addWidget(restore_button)
        buttons.addWidget(apply_button)
        buttons.addWidget(refresh_button)
        buttons.addStretch()

        note = QLabel(
            "Imported files are never executed. Applying a rice requires reviewing "
            "the changes and confirming first."
        )
        note.setWordWrap(True)
        note.setObjectName("note")

        layout = QVBoxLayout()
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(main_splitter, 1)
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
            "QLabel#details { color: #c8c9d8; padding: 7px 2px; }"
            "QLabel#sectionTitle { color: #d9d8ef; font-size: 15px; font-weight: 600; }"
            "QLabel#imagePreview { background: #191c28; border: 1px solid #303449;"
            " border-radius: 10px; color: #a6a8ba; padding: 8px; }"
            "QListWidget { background: #191c28; border: 1px solid #303449;"
            " border-radius: 10px; padding: 10px; }"
            "QListWidget::item { padding: 8px; border-radius: 6px; }"
            "QListWidget::item:selected { background: #34334d; }"
            "QPushButton { background: #34334d; border: 0; border-radius: 8px;"
            " padding: 10px 16px; color: #f2efff; }"
            "QPushButton:hover { background: #454361; }"
            "QSplitter::handle { background: #303449; width: 3px; }"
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
            self.assets.clear()
            self.image_preview.setText("No profile selected.")
        else:
            self.profiles.setEnabled(True)
            self.profiles.setCurrentRow(0)

    def show_profile_details(self, current: QListWidgetItem | None, _previous=None) -> None:
        if current is None:
            return
        profile = current.data(Qt.ItemDataRole.UserRole)
        if not profile:
            return

        self.current_profile = Path(profile["folder"])
        summary = inspect_profile(self.current_profile)
        components = summary["components"]
        component_text = ", ".join(components) if components else "No known configs detected"
        self.preview_images = summary["images"] + summary.get("videos", [])

        suffix = " (scan limit reached)" if summary["truncated"] else ""
        self.details.setText(
            f"Files: {profile['file_count']}    Imported: {profile['imported_at']}\n"
            f"Detected: {component_text}{suffix}\n"
            f"Location: {profile['folder']}"
        )

        self.assets.clear()
        for image_path in self.preview_images:
            item = QListWidgetItem(image_path.relative_to(self.current_profile).as_posix())
            item.setData(Qt.ItemDataRole.UserRole, image_path)
            self.assets.addItem(item)

        if self.assets.count():
            self.assets.setCurrentRow(0)
        else:
            self.image_preview.setText("No supported wallpaper or image files found.")
            self.save_wallpaper_button.setEnabled(False)
            self.play_live_button.setEnabled(False)

    def show_image_preview(self, current: QListWidgetItem | None, _previous=None) -> None:
        if current is None:
            self.play_live_button.setEnabled(False)
            return
        image_path = current.data(Qt.ItemDataRole.UserRole)
        if not image_path:
            self.save_wallpaper_button.setEnabled(False)
            self.play_live_button.setEnabled(False)
            return
        self.save_wallpaper_button.setEnabled(True)
        is_video = image_path.suffix.lower() in {".mp4", ".webm", ".mkv", ".mov"}
        self.play_live_button.setEnabled(is_video)
        if is_video:
            self.image_preview.setPixmap(QPixmap())
            self.image_preview.setText(
                "Live wallpaper video detected. Save it to the Live library below, then use "
                "Play live wallpaper to start silent playback on all displays.\n\n"
                f"{image_path.name}"
            )
            return

        reader = QImageReader(str(image_path))
        reader.setAutoTransform(True)
        original_size = reader.size()
        if original_size.isValid():
            reader.setScaledSize(
                original_size.scaled(
                    QSize(1200, 800), Qt.AspectRatioMode.KeepAspectRatio
                )
            )
        image = reader.read()
        if image.isNull():
            self.image_preview.setText("This image could not be previewed.")
            return
        pixmap = QPixmap.fromImage(image)
        self.image_preview.setPixmap(
            pixmap.scaled(
                self.image_preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        current = self.assets.currentItem()
        if current is not None:
            self.show_image_preview(current)

    def save_selected_wallpaper(self) -> None:
        if self.current_profile is None:
            return
        current = self.assets.currentItem()
        if current is None:
            return
        asset = current.data(Qt.ItemDataRole.UserRole)
        if not asset:
            return
        try:
            saved = save_wallpaper_asset(self.current_profile, asset)
        except (WallpaperError, OSError) as error:
            QMessageBox.warning(self, "Wallpaper save failed", str(error))
            return
        kind = "Live wallpaper" if saved.parent.name == "live" else "Wallpaper"
        QMessageBox.information(
            self,
            f"{kind} saved",
            f"Copied safely into your {kind.lower()} library:\n{saved}",
        )

    def play_selected_live_wallpaper(self) -> None:
        if self.current_profile is None:
            return
        current = self.assets.currentItem()
        if current is None:
            return
        asset = current.data(Qt.ItemDataRole.UserRole)
        if not asset or asset.suffix.lower() not in {".mp4", ".webm", ".mkv", ".mov"}:
            return
        replacing = live_wallpaper_running(self.live_wallpaper_process)
        prompt = (
            "This will replace the live wallpaper currently started by this app. "
            if replacing else "This will start a live wallpaper on all connected displays. "
        )
        prompt += (
            "mpvpaper will play the selected video silently and loop it. "
            "It may use CPU/GPU resources. The player will stop when you close this app. "
            "Continue?"
        )
        answer = QMessageBox.question(
            self,
            "Start live wallpaper",
            prompt,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            saved = save_wallpaper_asset(self.current_profile, asset)
            if replacing:
                stop_live_wallpaper(self.live_wallpaper_process)
            self.live_wallpaper_process = start_live_wallpaper(saved)
        except (WallpaperError, LiveWallpaperError, OSError) as error:
            self.live_wallpaper_process = None
            self.stop_live_button.setEnabled(False)
            QMessageBox.warning(self, "Live wallpaper unavailable", str(error))
            return
        self.stop_live_button.setEnabled(True)
        QMessageBox.information(
            self,
            "Live wallpaper started",
            "The selected video was started on all displays. "
            "Use Stop live wallpaper to end this app-managed session.",
        )
        QTimer.singleShot(1200, self.check_live_wallpaper_status)

    def check_live_wallpaper_status(self) -> None:
        if self.live_wallpaper_process is None:
            self.stop_live_button.setEnabled(False)
            return
        if not live_wallpaper_running(self.live_wallpaper_process):
            self.live_wallpaper_process = None
            self.stop_live_button.setEnabled(False)
            QMessageBox.warning(
                self,
                "Live wallpaper stopped",
                "mpvpaper exited. Check that it supports your current Wayland session.",
            )

    def stop_current_live_wallpaper(self) -> None:
        if self.live_wallpaper_process is None:
            self.stop_live_button.setEnabled(False)
            return
        try:
            stopped = stop_live_wallpaper(self.live_wallpaper_process)
        except OSError as error:
            QMessageBox.warning(self, "Could not stop live wallpaper", str(error))
            return
        self.live_wallpaper_process = None
        self.stop_live_button.setEnabled(False)
        QMessageBox.information(
            self,
            "Live wallpaper stopped",
            "The live wallpaper player started by this app has been stopped."
            if stopped else "No manager-started live wallpaper was running.",
        )

    def closeEvent(self, event) -> None:
        if self.live_wallpaper_process is not None:
            try:
                stop_live_wallpaper(self.live_wallpaper_process)
            except OSError:
                pass
            self.live_wallpaper_process = None
        super().closeEvent(event)

    def show_dependencies(self) -> None:
        if self.current_profile is None or not self.current_profile.is_dir():
            QMessageBox.information(
                self, "Dependency check", "Select an imported rice profile first."
            )
            return

        dependencies = check_dependencies(self.current_profile)
        if not dependencies:
            QMessageBox.information(
                self,
                "Dependency check",
                "No known external tools were detected. This does not guarantee "
                "that the rice has no dependencies.",
            )
            return

        lines = []
        for item in dependencies:
            status = "Available on PATH" if item["installed"] else "Not found on PATH"
            lines.append(
                f"{item['command']} — {status}\n"
                f"  Arch: {item['arch_package']} | Debian/Ubuntu: "
                f"{item['debian_package']}\n  {item['reason']}"
            )

        message = "\n\n".join(lines)
        message += (
            "\n\nThese are detection hints, not an installation list. "
            "Review package names for your distribution before installing anything. "
            "No packages were installed or changed."
        )
        QMessageBox.information(self, "Dependency check", message)

    def back_up_setup(self) -> None:
        try:
            backup = create_backup()
        except (BackupError, OSError) as error:
            QMessageBox.warning(self, "Backup failed", str(error))
            return
        QMessageBox.information(
            self,
            "Backup created",
            f"Your supported configuration folders were saved to:\n{backup}",
        )

    def restore_setup(self) -> None:
        try:
            backups = list_backups()
        except (BackupError, OSError) as error:
            QMessageBox.warning(self, "Restore unavailable", str(error))
            return
        if not backups:
            QMessageBox.information(
                self, "Restore backup", "No valid backups were found."
            )
            return

        labels = [f"{item['created_at']} — {item['folders']}" for item in backups]
        selected, accepted = QInputDialog.getItem(
            self, "Restore backup", "Choose a backup:", labels, 0, False
        )
        if not accepted or not selected:
            return
        index = labels.index(selected)
        backup_path = Path(backups[index]["folder"])
        confirmation = QMessageBox.question(
            self,
            "Confirm restore",
            "This will replace the supported configuration folders included in "
            "the selected backup. Existing supported folders will first be backed "
            "up automatically. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmation != QMessageBox.StandardButton.Yes:
            return
        try:
            restored = restore_backup(backup_path)
        except (BackupError, OSError) as error:
            QMessageBox.warning(self, "Restore failed", str(error))
            return
        QMessageBox.information(
            self,
            "Restore complete",
            f"Configuration restored from:\n{restored}",
        )

    def preview_and_apply(self) -> None:
        if self.current_profile is None:
            QMessageBox.information(
                self, "Apply rice", "Select an imported profile first."
            )
            return
        try:
            preview = preview_apply(self.current_profile)
        except (ApplyError, OSError) as error:
            QMessageBox.warning(self, "Cannot apply this rice", str(error))
            return

        overview = []
        file_details = []
        for item in preview["folders"]:
            action = (
                "REPLACE existing folder"
                if item["replaces_existing"]
                else "CREATE new folder"
            )
            overview.append(f"{item['name']} — {len(item['files'])} files ({action})")
            for relative_path in item["files"]:
                file_details.append(
                    f"{'Replace' if item['replaces_existing'] else 'Create'}: "
                    f"~/.config/{item['name']}/{relative_path}"
                )

        dialog = QMessageBox(self)
        dialog.setWindowTitle("Review every file before applying")
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setText(
            f"Profile: {self.current_profile.name}\n"
            f"Folders: {preview['folder_count']}    Files: {preview['file_count']}"
        )
        dialog.setInformativeText(
            "\n".join(overview)
            + "\n\nOpen 'Show Details' to inspect every file path. "
            "Existing supported configuration will be backed up first. "
            "The manager will not run scripts, install packages, or reload Hyprland. "
            "Some settings may take effect when the relevant app is next reloaded "
            "or a new session starts. Continue?"
        )
        dialog.setDetailedText("\n".join(file_details))
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            return

        try:
            result = apply_profile(self.current_profile)
        except (ApplyError, OSError) as error:
            QMessageBox.warning(self, "Apply failed", str(error))
            return

        backup_note = (
            f"Safety backup: {result['backup']}"
            if result["backup"] is not None
            else "No existing supported folders needed backing up."
        )
        QMessageBox.information(
            self,
            "Rice applied",
            f"Applied: {', '.join(result['applied'])}\n"
            f"Files copied: {result['file_count']}\n{backup_note}",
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
            self, "Rice imported", f"GitHub repository saved to:\n{imported}"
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
