from __future__ import annotations

from rice_manager import dependency_checker


def test_detects_config_components_and_command_references(tmp_path, monkeypatch) -> None:
    (tmp_path / "hypr").mkdir()
    (tmp_path / "hypr" / "hyprland.conf").write_text(
        "exec-once = waybar\nexec-once = swww img wallpaper\n"
    )
    (tmp_path / "kitty").mkdir()
    (tmp_path / "kitty" / "kitty.conf").write_text("font_size 11\n")

    monkeypatch.setattr(
        dependency_checker.shutil,
        "which",
        lambda command: "/usr/bin/" + command if command == "waybar" else None,
    )

    result = dependency_checker.check_dependencies(tmp_path)
    by_command = {item["command"]: item for item in result}

    assert by_command["hyprland"]["installed"] is False
    assert by_command["waybar"]["installed"] is True
    assert by_command["swww"]["arch_package"] == "swww"
    assert by_command["kitty"]["debian_package"] == "kitty"


def test_ignores_symlinked_config(tmp_path) -> None:
    outside = tmp_path.parent / "external.conf"
    outside.write_text("exec-once = waybar")
    (tmp_path / "linked.conf").symlink_to(outside)

    assert dependency_checker.check_dependencies(tmp_path) == []


def test_missing_profile_returns_empty_list(tmp_path) -> None:
    assert dependency_checker.check_dependencies(tmp_path / "missing") == []
