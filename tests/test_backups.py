from pathlib import Path

import pytest

from rice_manager.backups import (
    BackupError,
    create_backup,
    list_backups,
    restore_backup,
)


def make_config(home: Path, folder: str = "hypr", text: str = "original") -> Path:
    target = home / ".config" / folder
    target.mkdir(parents=True)
    (target / "settings.conf").write_text(text, encoding="utf-8")
    return target


def test_create_backup_copies_supported_config(tmp_path: Path) -> None:
    make_config(tmp_path)
    backup = create_backup(tmp_path)

    assert (backup / "hypr" / "settings.conf").read_text(encoding="utf-8") == "original"
    entries = list_backups(tmp_path)
    assert len(entries) == 1
    assert entries[0]["folder"] == backup
    assert "hypr" in str(entries[0]["folders"])


def test_restore_creates_pre_restore_backup(tmp_path: Path) -> None:
    config = make_config(tmp_path, text="before")
    backup = create_backup(tmp_path)
    (config / "settings.conf").write_text("changed", encoding="utf-8")

    restore_backup(backup, tmp_path)

    assert (config / "settings.conf").read_text(encoding="utf-8") == "before"
    backups = list_backups(tmp_path)
    assert len(backups) == 2
    assert any(
        (Path(item["folder"]) / "hypr" / "settings.conf").read_text(encoding="utf-8")
        == "changed"
        for item in backups
    )


def test_restore_into_empty_config_does_not_require_pre_backup(tmp_path: Path) -> None:
    make_config(tmp_path)
    backup = create_backup(tmp_path)
    (tmp_path / ".config" / "hypr").rename(tmp_path / ".config" / "hypr-away")
    (tmp_path / ".config" / "hypr-away").rename(tmp_path / ".config" / "other")
    (tmp_path / ".config" / "other").rename(tmp_path / "other")

    restore_backup(backup, tmp_path)

    assert (tmp_path / ".config" / "hypr" / "settings.conf").exists()


def test_backup_rejects_symlinked_config(tmp_path: Path) -> None:
    config = tmp_path / ".config"
    config.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret").write_text("not copied", encoding="utf-8")
    (config / "hypr").symlink_to(outside, target_is_directory=True)

    with pytest.raises(BackupError, match="Symbolic links"):
        create_backup(tmp_path)


def test_restore_rejects_backup_outside_library(tmp_path: Path) -> None:
    make_config(tmp_path)
    outside = tmp_path / "outside-backup"
    outside.mkdir()

    with pytest.raises(BackupError, match="inside the Rice Manager"):
        restore_backup(outside, tmp_path)


def test_backup_without_supported_folders_fails_clearly(tmp_path: Path) -> None:
    (tmp_path / ".config").mkdir()

    with pytest.raises(BackupError, match="No supported"):
        create_backup(tmp_path)
