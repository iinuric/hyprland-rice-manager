"""Read-only profile inspection for the rice preview panel."""

from __future__ import annotations

from pathlib import Path

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_SUFFIXES = {".mp4", ".webm", ".mkv", ".mov"}
MAX_SCAN_FILES = 20_000
MAX_IMAGE_PREVIEWS = 100

_COMPONENTS = {
    "Hyprland": ("hyprland.conf", "hyprland.lua"),
    "Waybar": ("config.jsonc", "config.json", "style.css"),
    "Kitty": ("kitty.conf",),
    "Dunst": ("dunstrc",),
    "Hyprlock": ("hyprlock.conf",),
    "Wofi / Rofi": ("config", "style.css"),
}


def inspect_profile(folder: str | Path) -> dict[str, object]:
    """Summarize a profile without executing or modifying any imported file."""
    root = Path(folder).resolve()
    if not root.is_dir():
        return {"components": [], "images": [], "videos": [], "file_count": 0, "truncated": False}

    components: set[str] = set()
    images: list[Path] = []
    videos: list[Path] = []
    file_count = 0
    truncated = False

    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        file_count += 1
        if file_count > MAX_SCAN_FILES:
            truncated = True
            break

        filename = path.name.lower()
        relative_parts = {part.lower() for part in path.relative_to(root).parts[:-1]}
        for component, known_files in _COMPONENTS.items():
            if component == "Wofi / Rofi":
                if {"wofi", "rofi"} & relative_parts:
                    components.add(component)
            elif filename in known_files or component.lower().split()[0] in relative_parts:
                components.add(component)

        if path.suffix.lower() in IMAGE_SUFFIXES and len(images) < MAX_IMAGE_PREVIEWS:
            images.append(path)
        elif path.suffix.lower() in VIDEO_SUFFIXES and len(videos) < MAX_IMAGE_PREVIEWS:
            videos.append(path)

    return {
        "components": sorted(components),
        "images": images,
        "videos": videos,
        "file_count": min(file_count, MAX_SCAN_FILES),
        "truncated": truncated,
    }
