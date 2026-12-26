"""Static dependency hints for imported rice profiles.

This module never executes profile files or invokes a package manager.
It reports likely tools and checks availability with shutil.which().
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

MAX_TEXT_BYTES = 512 * 1024
MAX_FILES_TO_SCAN = 2_000

# command, Arch package, Debian/Ubuntu package, reason
_KNOWN_TOOLS = {
    "hyprland": ("hyprland", "hyprland", "hyprland", "Hyprland compositor"),
    "waybar": ("waybar", "waybar", "waybar", "Status bar configuration"),
    "kitty": ("kitty", "kitty", "kitty", "Terminal configuration"),
    "dunst": ("dunst", "dunst", "dunst", "Notification daemon configuration"),
    "hyprlock": ("hyprlock", "hyprlock", "hyprlock", "Lock-screen configuration"),
    "wofi": ("wofi", "wofi", "wofi", "Application launcher configuration"),
    "rofi": ("rofi", "rofi-wayland", "rofi", "Application launcher configuration"),
    "swaybg": ("swaybg", "swaybg", "swaybg", "Wallpaper command referenced by the rice"),
    "swww": ("swww", "swww", "swww", "Wallpaper command referenced by the rice"),
    "hyprpaper": ("hyprpaper", "hyprpaper", "hyprpaper", "Wallpaper daemon configuration"),
    "grim": ("grim", "grim", "grim", "Screenshot command referenced by the rice"),
    "slurp": ("slurp", "slurp", "slurp", "Screenshot selection command referenced by the rice"),
    "wl-copy": ("wl-copy", "wl-clipboard", "wl-clipboard", "Clipboard command referenced by the rice"),
    "wl-paste": ("wl-paste", "wl-clipboard", "wl-clipboard", "Clipboard command referenced by the rice"),
    "playerctl": ("playerctl", "playerctl", "playerctl", "Media control command referenced by the rice"),
    "brightnessctl": ("brightnessctl", "brightnessctl", "brightnessctl", "Brightness command referenced by the rice"),
    "pamixer": ("pamixer", "pamixer", "pamixer", "Audio command referenced by the rice"),
    "nm-applet": ("nm-applet", "network-manager-applet", "network-manager-gnome", "Network tray applet referenced by the rice"),
    "blueman-applet": ("blueman-applet", "blueman", "blueman", "Bluetooth tray applet referenced by the rice"),
}

_COMPONENT_TO_TOOL = {
    "hyprland.conf": "hyprland",
    "hyprland.lua": "hyprland",
    "config.json": "waybar",
    "config.jsonc": "waybar",
    "kitty.conf": "kitty",
    "dunstrc": "dunst",
    "hyprlock.conf": "hyprlock",
}

_COMMAND_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_./-])(" + "|".join(map(re.escape, _KNOWN_TOOLS)) + r")(?![A-Za-z0-9_.-])"
)


def check_dependencies(folder: str | Path) -> list[dict[str, str | bool]]:
    """Return likely dependency hints and whether each executable is on PATH."""
    root = Path(folder).resolve()
    if not root.is_dir():
        return []

    detected: set[str] = set()
    scanned = 0
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        scanned += 1
        if scanned > MAX_FILES_TO_SCAN:
            break

        if path.name.lower() in _COMPONENT_TO_TOOL:
            detected.add(_COMPONENT_TO_TOOL[path.name.lower()])

        if path.suffix.lower() not in {".conf", ".lua", ".json", ".jsonc", ".sh", ".css"}:
            continue
        try:
            if path.stat().st_size > MAX_TEXT_BYTES:
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        detected.update(_COMMAND_PATTERN.findall(content))

    results = []
    for command in sorted(detected):
        executable, arch_package, debian_package, reason = _KNOWN_TOOLS[command]
        results.append({
            "command": executable,
            "arch_package": arch_package,
            "debian_package": debian_package,
            "reason": reason,
            "installed": shutil.which(executable) is not None,
        })
    return results
