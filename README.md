# Hyprland Rice Manager

A graphical desktop application for organizing, previewing, importing, and switching between Hyprland rice profiles.

## Planned features

- Keep multiple rice profiles in one place.
- Import from a local folder or GitHub repository.
- Preview profile files and wallpapers before applying.
- Back up the current configuration before changes.
- Restore a previous setup.
- Check for missing applications, themes, fonts, and other dependencies.
- Support modern Hyprland Lua configuration and traditional config files where practical.

## Current status

Early development. The first milestone is a safe profile browser and importer. Applying configurations will come later, after backup, validation, and confirmation flows are ready.

## Development

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m rice_manager
```

## Safety

The application must never silently overwrite desktop configuration. Applying a profile will require a backup, a clear change preview, and explicit confirmation.

## License

MIT
