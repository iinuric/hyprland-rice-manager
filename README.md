# Hyprland Rice Manager

A graphical desktop application for organizing Hyprland rice profiles.

## Features

- Import rice folders from your computer.
- Import public GitHub repositories, including a selected branch.
- Browse multiple profiles in a local rice library.
- Preview detected components such as Hyprland, Waybar, Kitty, Dunst, and Hyprlock.
- Browse and preview wallpaper and image assets inside an imported rice.
- Inspect profiles without executing their scripts or applying their configuration.
- Check likely external tools and whether their commands are available on PATH.
- Show package-name hints for Arch and Debian/Ubuntu without installing anything.
- Planned: backups, restore, and safe one-click apply.

## Current status

Early development. Local-folder and public GitHub importing, profile inspection, and image previews are implemented. Imported profiles are stored under `~/.local/share/hyprland-rice-manager/profiles`.

The preview scanner reads filenames and image assets only. The dependency checker statically scans a limited set of text configuration files for known command names and checks availability with PATH lookup. These results are hints, not a complete dependency manifest. Neither feature executes scripts, sources configuration files, installs packages, or modifies your desktop. Image previews are limited to common formats (PNG, JPEG, WebP, and BMP), and scanners have file-count limits to keep very large repositories manageable.

## Importing from GitHub

Use **Import from GitHub** and paste a public repository URL, for example:

```text
https://github.com/owner/repository
https://github.com/owner/repository/tree/branch-name
```

Private repositories are not supported yet. GitHub imports are limited to a 50 MB download and 250 MB extracted size. Unsafe archive paths, symbolic links, special files, and duplicate paths are rejected.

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

Backups, restore, and safe one-click apply are still planned. Applying a profile will require a backup, a clear change preview, dependency review, and explicit confirmation.

## License

MIT
