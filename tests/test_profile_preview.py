from __future__ import annotations

from rice_manager.profile_preview import inspect_profile


def test_inspect_detects_common_components_and_images(tmp_path) -> None:
    (tmp_path / "hypr").mkdir()
    (tmp_path / "hypr" / "hyprland.conf").write_text("monitor=,preferred,auto,1")
    (tmp_path / "waybar").mkdir()
    (tmp_path / "waybar" / "style.css").write_text("/* theme */")
    (tmp_path / "wallpaper.png").write_bytes(b"not a real image")

    result = inspect_profile(tmp_path)

    assert result["components"] == ["Hyprland", "Waybar"]
    assert result["file_count"] == 3
    assert result["images"] == [tmp_path / "wallpaper.png"]
    assert result["truncated"] is False


def test_inspect_empty_profile(tmp_path) -> None:
    result = inspect_profile(tmp_path)
    assert result["components"] == []
    assert result["images"] == []
    assert result["file_count"] == 0


def test_inspect_ignores_symlinks(tmp_path) -> None:
    outside = tmp_path.parent / "outside.conf"
    outside.write_text("not part of this profile")
    (tmp_path / "linked.conf").symlink_to(outside)

    result = inspect_profile(tmp_path)

    assert result["file_count"] == 0
