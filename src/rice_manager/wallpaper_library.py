"""Save wallpaper assets from imported profiles into an app-managed library."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_SUFFIXES = {".mp4", ".webm", ".mkv", ".mov"}
MAX_WALLPAPER_BYTES = 500 * 1024 * 1024


class WallpaperError(ValueError):
    """Raised when a wallpaper asset cannot be safely saved."""


def wallpaper_library_directory(kind: str | None = None) -> Path:
    """Return the app-managed wallpaper library, optionally by asset kind."""
    root = Path.home() / ".local" / "share" / "hyprland-rice-manager" / "wallpapers"
    root.mkdir(parents=True, exist_ok=True)
    if root.is_symlink():
        raise WallpaperError("The wallpaper library path cannot be a symbolic link.")
    if kind is None:
        return root
    if kind not in {"static", "live"}:
        raise WallpaperError("Unknown wallpaper type.")
    destination = root / kind
    destination.mkdir(exist_ok=True)
    if destination.is_symlink():
        raise WallpaperError("The wallpaper destination cannot be a symbolic link.")
    return destination


def save_wallpaper_asset(profile: str | Path, asset: str | Path) -> Path:
    """Copy one image or video from a profile without overwriting existing files."""
    profile_root = Path(profile).expanduser()
    if profile_root.is_symlink() or not profile_root.is_dir():
        raise WallpaperError("Select a valid imported profile.")

    root = profile_root.resolve()
    source = Path(asset).expanduser().absolute()
    try:
        lexical_relative = source.relative_to(root)
    except ValueError:
        raise WallpaperError("Choose an asset located inside the selected profile.") from None

    current = root
    for part in lexical_relative.parts:
        current = current / part
        if current.is_symlink():
            raise WallpaperError("Symbolic-link wallpaper assets are not supported.")

    try:
        resolved = source.resolve(strict=True)
        relative = resolved.relative_to(root)
    except (OSError, ValueError):
        raise WallpaperError("Choose an asset located inside the selected profile.") from None
    if relative != lexical_relative:
        raise WallpaperError("Symbolic-link wallpaper assets are not supported.")

    if not resolved.is_file():
        raise WallpaperError("The selected wallpaper is not a regular file.")

    extension = resolved.suffix
    suffix = extension.lower()
    if suffix in IMAGE_SUFFIXES:
        kind = "static"
    elif suffix in VIDEO_SUFFIXES:
        kind = "live"
    else:
        raise WallpaperError("Supported formats: PNG, JPEG, WebP, BMP, MP4, WebM, MKV, and MOV.")

    size = resolved.stat().st_size
    if size <= 0:
        raise WallpaperError("The selected wallpaper file is empty.")
    if size > MAX_WALLPAPER_BYTES:
        raise WallpaperError("Wallpaper files must be 500 MB or smaller.")

    destination_dir = wallpaper_library_directory(kind)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", resolved.stem).strip(".-_")[:80]
    stem = stem or "wallpaper"
    destination = destination_dir / f"{stem}{extension}"
    counter = 2
    while destination.exists():
        destination = destination_dir / f"{stem}-{counter}{extension}"
        counter += 1

    try:
        with resolved.open("rb") as source_file, destination.open("xb") as target_file:
            shutil.copyfileobj(source_file, target_file)
    except OSError:
        destination.unlink(missing_ok=True)
        raise
    return destination
