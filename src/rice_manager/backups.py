"""Safe backups and restores for a small allowlist of desktop configuration folders.

The module never runs imported files. Restore is an explicit library operation and
creates a fresh backup of the current configuration before replacing anything.
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


CONFIG_NAMES = (
    "hypr",
    "waybar",
    "kitty",
    "dunst",
    "hyprlock",
    "wofi",
    "rofi",
    "gtk-3.0",
    "gtk-4.0",
    "Kvantum",
)
MANIFEST_NAME = ".rice-manager-backup.json"


class BackupError(ValueError):
    """Raised when a backup or restore cannot be completed safely."""


def backup_directory(home: Path | None = None) -> Path:
    base = (home or Path.home()) / ".local/share/hyprland-rice-manager/backups"
    base.mkdir(parents=True, exist_ok=True)
    if base.is_symlink():
        raise BackupError("The backup directory cannot be a symbolic link.")
    return base


def _config_root(home: Path) -> Path:
    root = home / ".config"
    if root.is_symlink():
        raise BackupError("The .config directory is a symbolic link; refusing to follow it.")
    return root


def _validate_tree(root: Path) -> None:
    if root.is_symlink():
        raise BackupError(f"Symbolic links are not supported: {root.name}")
    if not root.is_dir():
        raise BackupError(f"Expected a configuration folder: {root.name}")
    for item in root.rglob("*"):
        if item.is_symlink():
            raise BackupError(f"Symbolic links are not supported: {item.relative_to(root)}")
        if not item.is_dir() and not item.is_file():
            raise BackupError(f"Unsupported special file: {item.relative_to(root)}")


def _unique_backup_path(root: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidate = root / f"backup-{stamp}-{uuid4().hex[:8]}"
    if candidate.exists():
        raise BackupError("Could not allocate a unique backup folder.")
    return candidate


def create_backup(home: Path | None = None) -> Path:
    """Back up existing allowlisted folders from ~/.config without following links."""
    home_path = (home or Path.home()).expanduser()
    config = _config_root(home_path)
    if not config.exists() or not config.is_dir():
        raise BackupError("No .config directory was found.")

    sources: list[Path] = []
    for name in CONFIG_NAMES:
        source = config / name
        if source.exists():
            _validate_tree(source)
            sources.append(source)
    if not sources:
        raise BackupError("No supported configuration folders were found to back up.")

    root = backup_directory(home_path)
    destination = _unique_backup_path(root)
    destination.mkdir(mode=0o700)
    try:
        for source in sources:
            shutil.copytree(source, destination / source.name, symlinks=False)
        manifest = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "folders": [source.name for source in sources],
        }
        (destination / MANIFEST_NAME).write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return destination


def list_backups(home: Path | None = None) -> list[dict[str, str | Path]]:
    """List valid backup folders, newest first."""
    root = backup_directory(home)
    result: list[dict[str, str | Path]] = []
    for folder in sorted(root.iterdir(), key=lambda item: item.name, reverse=True):
        manifest_file = folder / MANIFEST_NAME
        if folder.is_symlink() or not folder.is_dir() or manifest_file.is_symlink():
            continue
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            folders = manifest.get("folders")
            if not isinstance(folders, list) or not folders:
                continue
            if any(name not in CONFIG_NAMES for name in folders):
                continue
            result.append({
                "folder": folder,
                "created_at": str(manifest.get("created_at", "")),
                "folders": ", ".join(folders),
            })
        except (OSError, ValueError, TypeError):
            continue
    return result


def restore_backup(backup: str | Path, home: Path | None = None) -> Path:
    """Restore a backup after first saving the current supported configuration.

    Only folders named in the backup manifest are replaced. Existing folders are
    protected by the automatic pre-restore backup. No commands or scripts run.
    """
    home_path = (home or Path.home()).expanduser()
    root = backup_directory(home_path).resolve()
    selected = Path(backup).expanduser()
    if selected.is_symlink():
        raise BackupError("A backup folder cannot be a symbolic link.")
    try:
        selected_resolved = selected.resolve(strict=True)
        selected_resolved.relative_to(root)
    except (OSError, ValueError):
        raise BackupError("Choose a backup inside the Rice Manager backup library.") from None
    if not selected_resolved.is_dir():
        raise BackupError("The selected backup is not a folder.")

    manifest_file = selected_resolved / MANIFEST_NAME
    if manifest_file.is_symlink() or not manifest_file.is_file():
        raise BackupError("The selected folder has no valid backup manifest.")
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        names = manifest.get("folders")
    except (OSError, ValueError):
        raise BackupError("The backup manifest could not be read.") from None
    if (
        not isinstance(names, list)
        or not names
        or any(not isinstance(name, str) or name not in CONFIG_NAMES for name in names)
        or len(set(names)) != len(names)
    ):
        raise BackupError("The backup manifest contains unsupported folder names.")

    for name in names:
        source = selected_resolved / name
        _validate_tree(source)

    config = _config_root(home_path)
    if config.exists() and not config.is_dir():
        raise BackupError("The .config path is not a directory.")

    # Protect existing supported configuration before replacing any of it.
    if any((config / name).exists() for name in names):
        create_backup(home_path)
    config.mkdir(parents=True, exist_ok=True)

    for name in names:
        source = selected_resolved / name
        target = config / name
        if target.is_symlink():
            raise BackupError(f"Refusing to replace symbolic link: {name}")
        if target.exists():
            _validate_tree(target)
            shutil.rmtree(target)
        shutil.copytree(source, target, symlinks=False)

    return selected_resolved
