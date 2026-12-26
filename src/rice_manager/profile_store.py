"""Safe local profile storage. Imported files are stored as data, never executed."""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path


class ProfileError(ValueError):
    """Raised when a profile cannot be safely imported."""


def profiles_directory() -> Path:
    """Return the user's application data directory for rice profiles."""
    base = Path.home() / ".local" / "share" / "hyprland-rice-manager" / "profiles"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", name.strip()).strip(".-_")
    return cleaned[:64] or "rice-profile"


def _check_source(source: Path) -> None:
    if not source.exists() or not source.is_dir():
        raise ProfileError("Choose a folder that exists.")
    if source.is_symlink():
        raise ProfileError("Symbolic-link folders cannot be imported.")
    found_file = False
    for item in source.rglob("*"):
        if item.is_symlink():
            raise ProfileError(f"Symbolic links are not supported: {item.relative_to(source)}")
        if item.is_file():
            found_file = True
        elif not item.is_dir():
            raise ProfileError(f"Unsupported special file: {item.relative_to(source)}")
    if not found_file:
        raise ProfileError("That folder is empty.")


def import_profile(source_folder: str | Path) -> Path:
    """Copy a folder into the library after checking its contents."""
    source = Path(source_folder).expanduser()
    _check_source(source)
    source = source.resolve()
    name = _safe_name(source.name)
    destination = profiles_directory() / name
    suffix = 2
    while destination.exists():
        destination = profiles_directory() / f"{name}-{suffix}"
        suffix += 1

    try:
        shutil.copytree(source, destination, symlinks=False)
        files = sum(1 for path in destination.rglob("*") if path.is_file())
        metadata = {
            "name": source.name,
            "imported_at": datetime.now(timezone.utc).isoformat(),
            "file_count": files,
        }
        (destination / ".rice-manager.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
    except OSError:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return destination


def list_profiles() -> list[dict[str, str | int | Path]]:
    """Return imported profile metadata, ignoring incomplete imports."""
    root = profiles_directory()
    profiles: list[dict[str, str | int | Path]] = []
    for folder in sorted(root.iterdir(), key=lambda path: path.name.casefold()):
        metadata_file = folder / ".rice-manager.json"
        if not folder.is_dir() or not metadata_file.is_file():
            continue
        try:
            metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
            profiles.append({
                "name": str(metadata.get("name", folder.name)),
                "folder": folder,
                "file_count": int(metadata.get("file_count", 0)),
                "imported_at": str(metadata.get("imported_at", "")),
            })
        except (OSError, ValueError, TypeError):
            continue
    return profiles
