"""Explicitly start and stop app-managed live wallpapers on Hyprland."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from subprocess import Popen

from rice_manager.wallpaper_library import (
    VIDEO_SUFFIXES,
    WallpaperError,
    wallpaper_library_directory,
)


class LiveWallpaperError(RuntimeError):
    """Raised when live wallpaper playback cannot be started or stopped safely."""


def _validated_library_video(video: str | Path) -> Path:
    library = wallpaper_library_directory("live").resolve()
    candidate = Path(video).expanduser().absolute()
    try:
        relative = candidate.relative_to(library)
    except ValueError:
        raise LiveWallpaperError(
            "Choose a video saved in the manager's Live wallpaper library."
        ) from None

    current = library
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise LiveWallpaperError("Symbolic-link video files are not supported.")

    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(library)
    except (OSError, ValueError):
        raise LiveWallpaperError("The selected live wallpaper is not in the library.") from None

    if resolved != candidate or not resolved.is_file():
        raise LiveWallpaperError("The selected live wallpaper is not a regular file.")
    if resolved.suffix.lower() not in VIDEO_SUFFIXES:
        raise LiveWallpaperError("Choose a supported video file.")
    if resolved.stat().st_size <= 0:
        raise LiveWallpaperError("The selected video file is empty.")
    return resolved


def start_live_wallpaper(video: str | Path) -> Popen:
    """Start mpvpaper on all outputs; the caller owns and must stop the process."""
    if not os.environ.get("WAYLAND_DISPLAY"):
        raise LiveWallpaperError("A Wayland session is required.")
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        raise LiveWallpaperError("This feature currently requires a Hyprland session.")

    executable = shutil.which("mpvpaper")
    if executable is None:
        raise LiveWallpaperError(
            "mpvpaper is not installed or is not available on PATH. "
            "No package was installed."
        )

    path = _validated_library_video(video)
    command = [
        executable,
        "--auto-pause",
        "--mpv-options",
        "no-audio loop-file=inf",
        "ALL",
        str(path),
    ]
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
    except OSError as error:
        raise LiveWallpaperError(f"Could not start mpvpaper: {error}") from error
    return process


def stop_live_wallpaper(process: Popen | None) -> bool:
    """Stop only the process handle created by this application."""
    if process is None or process.poll() is not None:
        return False
    process.terminate()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=3)
    return True


def live_wallpaper_running(process: Popen | None) -> bool:
    """Return whether the manager-owned player process is still running."""
    return process is not None and process.poll() is None
