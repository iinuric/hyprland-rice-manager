# Hyprland Rice Manager v0.1.0-alpha.1

The first public alpha release of Hyprland Rice Manager.

## Included

- Import rice profiles from local folders and public GitHub repositories.
- Inspect detected Hyprland, Waybar, Kitty, Dunst, Hyprlock, and Wofi/Rofi components.
- Preview supported image assets and identify live-wallpaper videos.
- Save static images and live videos into separate app-managed libraries.
- Start and stop silent, looping live wallpapers with mpvpaper on Hyprland Wayland.
- Check likely external tools and show package-name hints without installing packages.
- Back up and restore supported desktop configuration folders.
- Preview exact file changes before applying supported configuration folders.
- Automatically back up existing supported configuration before applying; attempt rollback if copying fails.

## Requirements

- Linux with Python 3.11 or newer.
- A graphical desktop session.
- PySide6 (installed as a project dependency).
- For live-wallpaper playback only: Hyprland on Wayland and mpvpaper installed separately.

## Known limitations

- This is an early alpha; expect rough edges.
- Private GitHub repositories are not supported.
- Dependency detection is a limited static scan, not a complete dependency manifest.
- Only the documented configuration folders are backed up and applied.
- Static wallpaper activation is not implemented yet.
- Live wallpaper playback runs only while the manager remains open; no persistent startup service is created.
- Imported scripts are not executed, and packages are never installed automatically.

Please report bugs and compatibility issues through the repository's GitHub Issues page.
