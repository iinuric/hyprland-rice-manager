# Hyprland Rice Manager

A graphical desktop application for organizing Hyprland rice profiles.

## Features

- Import rice folders from your computer.
- Import public GitHub repositories, including a selected branch.
- Browse multiple profiles in a local rice library.
- Preview detected components such as Hyprland, Waybar, Kitty, Dunst, and Hyprlock.
- Browse and preview wallpaper and image assets inside an imported rice.
- Inspect profiles without executing their scripts or applying their configuration.
- Planned: dependency checks, backups, restore, and safe one-click apply.

## Current status

Early development. Local-folder and public GitHub importing, profile inspection, and image previews are implemented. Imported profiles are stored under `~/.local/share/hyprland-rice-manager/profiles`.

The preview scanner reads filenames and image assets only. It does not execute scripts, source configuration files, install packages, or modify your desktop. Image previews are limited to common formats (PNG, JPEG, WebP, and BMP), and the scanner has a file-count limit to keep very large repositories manageable.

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

Applying a profile will require a backup, a clear change preview, dependency checks, and explicit confirmation. Those features are not implemented yet.

## License

MIT
