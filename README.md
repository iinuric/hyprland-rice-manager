# Hyprland Rice Manager

A graphical desktop application for organizing, previewing, importing, and switching between Hyprland rice profiles.

## Features

- Import rice folders into a local profile library.
- Browse imported profiles and see basic file information.
- Keep multiple profiles separately.
- Planned: GitHub import, previews, dependency checks, backups, restore, and safe apply.

## Current status

Early development. Local folder importing is implemented. Imported files are stored under `~/.local/share/hyprland-rice-manager/profiles`. The app does not execute imported files or apply them to your desktop.

## Development

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m rice_manager
```

## Safety

Importing only copies files into the application's data directory. Symbolic links and special files are rejected. Applying a profile will require a backup, a clear change preview, and explicit confirmation.

## License

MIT
