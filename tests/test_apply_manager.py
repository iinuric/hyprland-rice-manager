from pathlib import Path

import pytest

from rice_manager.apply_manager import ApplyError, apply_profile, preview_apply


def make_profile(root: Path, layout: str = "direct") -> Path:
    profile = root / "sample-rice"
    if layout == "dot-config":
        config = profile / ".config"
    else:
        config = profile
    (config / "hypr").mkdir(parents=True)
    (config / "hypr" / "hyprland.conf").write_text(
        "general { gaps_in = 5 }", encoding="utf-8"
    )
    (config / "waybar").mkdir()
    (config / "waybar" / "config.jsonc").write_text("{}", encoding="utf-8")
    return profile


def test_preview_lists_supported_folders_without_modifying_home(tmp_path: Path) -> None:
    profile = make_profile(tmp_path)
    home = tmp_path / "home"
    home.mkdir()

    preview = preview_apply(profile, home)

    assert preview["folder_count"] == 2
    assert preview["file_count"] == 2
    planned_files = {
        path
        for folder in preview["folders"]
        for path in folder["files"]
    }
    assert planned_files == {"hyprland.conf", "config.jsonc"}
    assert not (home / ".config").exists()


@pytest.mark.parametrize("layout", ["direct", "dot-config"])
def test_apply_installs_profile_and_backs_up_existing_config(
    tmp_path: Path, layout: str
) -> None:
    profile = make_profile(tmp_path, layout)
    home = tmp_path / "home"
    old = home / ".config" / "hypr"
    old.mkdir(parents=True)
    (old / "old.conf").write_text("old", encoding="utf-8")

    result = apply_profile(profile, home)

    assert (home / ".config" / "hypr" / "hyprland.conf").exists()
    assert (home / ".config" / "waybar" / "config.jsonc").exists()
    assert result["backup"] is not None
    assert (Path(result["backup"]) / "hypr" / "old.conf").exists()


def test_apply_into_empty_config_does_not_create_empty_backup(tmp_path: Path) -> None:
    profile = make_profile(tmp_path)
    home = tmp_path / "home"
    home.mkdir()

    result = apply_profile(profile, home)

    assert result["backup"] is None
    assert (home / ".config" / "hypr" / "hyprland.conf").exists()


def test_preview_rejects_symbolic_links_in_profile(tmp_path: Path) -> None:
    profile = make_profile(tmp_path)
    outside = tmp_path / "outside.conf"
    outside.write_text("not part of profile", encoding="utf-8")
    (profile / "hypr" / "linked.conf").symlink_to(outside)

    with pytest.raises(ApplyError, match="Symbolic links"):
        preview_apply(profile, tmp_path / "home")


def test_preview_rejects_profile_without_supported_config(tmp_path: Path) -> None:
    profile = tmp_path / "empty-rice"
    profile.mkdir()

    with pytest.raises(ApplyError, match="No supported"):
        preview_apply(profile, tmp_path / "home")


def test_preview_rejects_symlinked_config_root(tmp_path: Path) -> None:
    profile = make_profile(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    outside = tmp_path / "outside-config"
    outside.mkdir()
    (home / ".config").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ApplyError, match="symbolic link"):
        preview_apply(profile, home)


def test_apply_refuses_symlinked_destination_without_changing_it(tmp_path: Path) -> None:
    profile = make_profile(tmp_path)
    home = tmp_path / "home"
    config = home / ".config"
    config.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep", encoding="utf-8")
    (config / "hypr").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ApplyError):
        apply_profile(profile, home)

    assert (outside / "keep.txt").read_text(encoding="utf-8") == "keep"
    assert (config / "hypr").is_symlink()
    assert not (config / "waybar").exists()
