# Hyprland Rice Manager

A graphical desktop application for organizing Hyprland rice profiles.

## Features

- Import rice folders from your computer.
- Import public GitHub repositories, including a selected branch.
- Browse imported profiles and see basic file information.
- Keep multiple profiles separately in a local library.
- Planned: profile previews, dependency checks, backups, restore, and safe apply.

## Current status

Early development. Local-folder and public GitHub importing are implemented. Imported profiles are stored under `~/.local/share/hyprland-rice-manager/profiles`.

The application treats imported repositories as data: it does not run scripts, install packages, or apply configuration files to your desktop.

## Importing from GitHub

Use **Import from GitHub** and paste a public repository URL, for example:

```text
https://github.com/owner/repository
https://github.com/owner/repository/tree/branch-name
```

Private repositories are not supported yet. GitHub imports are limited to a 50 MB download and 250 MB extracted size. Unsafe archive paths, symbolic links, and special files are rejected.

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
