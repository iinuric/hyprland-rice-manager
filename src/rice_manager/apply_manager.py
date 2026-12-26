"""Preview and safely install supported configuration folders from a rice profile.

Applying copies configuration data into ~/.config. It never executes scripts,
reloads Hyprland, installs packages, or starts applications.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from rice_manager.backups import CONFIG_NAMES, BackupError, create_backup


class ApplyError(ValueError):
    """Raised when a profile cannot be safely applied."""


MAX_APPLY_FILES = 5000


def _profile_sources(profile: Path) -> dict[str, Path]:
    if profile.is_symlink() or not profile.is_dir():
        raise ApplyError("Select a valid imported profile folder.")

    roots = [profile]
    nested_config = profile / ".config"
    if nested_config.exists():
        if nested_config.is_symlink() or not nested_config.is_dir():
            raise ApplyError("The profile's .config entry is not a safe folder.")
        roots.insert(0, nested_config)

    found: dict[str, Path] = {}
    for root in roots:
        for name in CONFIG_NAMES:
            candidate = root / name
            if not candidate.exists():
                continue
            if candidate.is_symlink() or not candidate.is_dir():
                raise ApplyError(f"Unsupported profile entry: {candidate.relative_to(profile)}")
            if name in found:
                raise ApplyError(
                    f"The profile contains more than one {name} configuration folder."
                )
            found[name] = candidate

    if not found:
        raise ApplyError(
            "No supported configuration folders were found. Expected folders such "
            "as hypr, waybar, kitty, or dunst at the profile root or inside .config."
        )
    return found


def _validate_tree(root: Path) -> list[str]:
    files: list[str] = []
    for item in root.rglob("*"):
        if item.is_symlink():
            raise ApplyError(f"Symbolic links are not supported: {item.relative_to(root)}")
        if item.is_file():
            files.append(item.relative_to(root).as_posix())
            if len(files) > MAX_APPLY_FILES:
                raise ApplyError(
                    f"A rice may contain at most {MAX_APPLY_FILES} supported config "
                    "files for one-click apply."
                )
        elif not item.is_dir():
            raise ApplyError(f"Unsupported special file: {item.relative_to(root)}")
    return sorted(files)


def preview_apply(profile: str | Path, home: Path | None = None) -> dict[str, object]:
    """Return a read-only summary of folders that would be installed."""
    profile_path = Path(profile).expanduser()
    sources = _profile_sources(profile_path)
    config = (home or Path.home()) / ".config"
    if config.is_symlink():
        raise ApplyError("The .config directory is a symbolic link; refusing to follow it.")
    details = []
    total_files = 0
    for name, source in sorted(sources.items()):
        file_paths = _validate_tree(source)
        total_files += len(file_paths)
        if total_files > MAX_APPLY_FILES:
            raise ApplyError(
                f"A rice may contain at most {MAX_APPLY_FILES} supported config "
                "files for one-click apply."
            )
        target = config / name
        details.append({
            "name": name,
            "source": source,
            "target": target,
            "files": file_paths,
            "replaces_existing": target.exists(),
        })
    return {
        "folders": details,
        "folder_count": len(details),
        "file_count": total_files,
        "replaces_existing": any(item["replaces_existing"] for item in details),
    }


def apply_profile(profile: str | Path, home: Path | None = None) -> dict[str, object]:
    """Install supported profile folders after backing up existing destinations.

    Copies are staged on the same filesystem, then swapped into place. If a swap
    fails, already replaced destinations are rolled back from the staging area.
    """
    home_path = (home or Path.home()).expanduser()
    preview = preview_apply(profile, home_path)
    details = preview["folders"]
    config = home_path / ".config"
    config.mkdir(parents=True, exist_ok=True)

    if preview["replaces_existing"]:
        try:
            backup = create_backup(home_path)
        except (BackupError, OSError) as error:
            raise ApplyError(f"Could not create the safety backup: {error}") from error
    else:
        backup = None

    stage_root = Path(tempfile.mkdtemp(prefix=".rice-manager-apply-", dir=config))
    staged = stage_root / "staged"
    previous = stage_root / "previous"
    staged.mkdir()
    previous.mkdir()
    replaced: list[str] = []
    installed: list[str] = []

    try:
        for item in details:
            name = str(item["name"])
            source = Path(item["source"])
            _validate_tree(source)
            shutil.copytree(source, staged / name, symlinks=False)

        for item in details:
            name = str(item["name"])
            target = config / name
            if target.is_symlink():
                raise ApplyError(f"Refusing to replace symbolic link: {name}")
            if target.exists():
                if not target.is_dir():
                    raise ApplyError(f"Target is not a directory: {target}")
                if target.is_symlink() or any(p.is_symlink() for p in target.rglob("*")):
                    raise ApplyError(f"Target contains symbolic links: {name}")
                os.replace(target, previous / name)
                replaced.append(name)
            os.replace(staged / name, target)
            installed.append(name)
    except Exception as error:
        for name in reversed(installed):
            target = config / name
            if target.exists():
                shutil.rmtree(target)
        for name in reversed(replaced):
            saved = previous / name
            if saved.exists():
                os.replace(saved, config / name)
        if isinstance(error, ApplyError):
            raise
        raise ApplyError(f"Applying the profile failed; previous folders were restored: {error}") from error
    finally:
        shutil.rmtree(stage_root, ignore_errors=True)

    return {
        "backup": backup,
        "applied": [str(item["name"]) for item in details],
        "file_count": preview["file_count"],
    }
