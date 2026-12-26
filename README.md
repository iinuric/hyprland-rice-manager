# Hyprland Rice Manager

A graphical desktop application for organizing Hyprland rice profiles.

## Features

- Import rice folders from your computer.
- Import public GitHub repositories, including a selected branch.
- Browse multiple profiles in a local rice library.
- Preview detected components such as Hyprland, Waybar, Kitty, Dunst, and Hyprlock.
- Browse and preview wallpaper image assets and detect live-wallpaper video files inside an imported rice.
- Save selected static wallpapers and live-wallpaper videos into separate app-managed libraries without overwriting existing files.
- Start and stop saved live wallpapers on all Hyprland displays using mpvpaper, with explicit confirmation.
- Inspect profiles without executing their scripts or applying their configuration.
- Check likely external tools and whether their commands are available on PATH.
- Show package-name hints for Arch and Debian/Ubuntu without installing anything.
- Back up supported desktop configuration folders into a timestamped local backup library.
- Restore a selected backup after an explicit confirmation, with an automatic pre-restore backup.
- Preview the exact file paths and whether each will be created or replaced before applying a rice.
- Apply supported configuration folders with automatic backup and rollback on copy errors.

## Current status

**Alpha release: `v0.1.0-alpha.1`.** The application is usable for testing, but it is an early release. Local-folder and public GitHub importing, profile inspection, image previews, dependency hints, configuration backup/restore, guarded profile application, and opt-in live-wallpaper playback are implemented. Imported profiles are stored under `~/.local/share/hyprland-rice-manager/profiles`.

The backup feature currently covers selected folders under `~/.config`: Hyprland, Waybar, Kitty, Dunst, Hyprlock, Wofi, Rofi, GTK 3/4, and Kvantum. It does not back up the entire home directory. Symbolic links and special files are rejected. Restoring replaces only folders present in the selected backup, asks for confirmation in the GUI, and automatically backs up existing supported configuration first. No scripts or commands are run during backup or restore.

The apply feature accepts supported configuration folders at the profile root or inside `.config`. It only writes the allowlisted folders under `~/.config`; it does not run scripts, install packages, reload Hyprland, or start applications. Existing supported configuration is backed up before replacement. Files may take effect when the relevant application is next reloaded or a new session starts.

The preview scanner reads filenames, image assets, and supported live-wallpaper video filenames only. Selected images and videos can be copied into separate app-managed wallpaper libraries under `~/.local/share/hyprland-rice-manager/wallpapers/static` and `~/.local/share/hyprland-rice-manager/wallpapers/live`. Existing files are never overwritten. On Hyprland Wayland sessions, the app can start `mpvpaper` to play a saved video silently on all displays in a loop, with automatic pausing when the wallpaper is hidden. The user must confirm before playback starts. The app starts only its own player process, provides a Stop control, and stops that process when the app closes. It does not install mpvpaper or create a startup service. The dependency checker statically scans a limited set of text configuration files for known command names and checks availability with PATH lookup. These results are hints, not a complete dependency manifest. Neither feature executes scripts, sources configuration files, installs packages, or modifies your desktop. Image previews are limited to common formats (PNG, JPEG, WebP, and BMP), and scanners have file-count limits to keep very large repositories manageable.

## Importing from GitHub

Use **Import from GitHub** and paste a public repository URL, for example:

```text
https://github.com/owner/repository
https://github.com/owner/repository/tree/branch-name
```

Private repositories are not supported yet. GitHub imports are limited to a 50 MB download and 250 MB extracted size. Unsafe archive paths, symbolic links, special files, and duplicate paths are rejected.

## Installation

Requires Python 3.11 or newer and a graphical Linux desktop session. Create a virtual environment, install the wheel from the GitHub Release, then launch `rice-manager`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install ./hyprland_rice_manager-0.1.0a1-py3-none-any.whl
rice-manager
```

For live-wallpaper playback, use a Hyprland Wayland session and install `mpvpaper` separately. The manager does not install it automatically.

## Development

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m rice_manager
```

Run the tests with:

```bash
pytest
```

## Safety roadmap

Broader component support, deeper dependency manifests, static wallpaper activation, and optional persistent live-wallpaper startup remain planned. Applying configuration requires a clear change preview and explicit confirmation.

## License

MIT
