from __future__ import annotations

import pytest

from rice_manager.wallpaper_library import (
    WallpaperError,
    save_wallpaper_asset,
)


def test_save_static_wallpaper_to_managed_library(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path / "home")
    profile = tmp_path / "profile"
    profile.mkdir()
    asset = profile / "Blue wallpaper.PNG"
    asset.write_bytes(b"image-data")

    saved = save_wallpaper_asset(profile, asset)

    assert saved.parent.name == "static"
    assert saved.name == "Blue-wallpaper.PNG"
    assert saved.read_bytes() == b"image-data"


def test_save_live_wallpaper_video(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path / "home")
    profile = tmp_path / "profile"
    profile.mkdir()
    asset = profile / "loop.webm"
    asset.write_bytes(b"video-data")

    saved = save_wallpaper_asset(profile, asset)

    assert saved.parent.name == "live"
    assert saved.suffix == ".webm"
    assert saved.read_bytes() == b"video-data"


def test_existing_wallpaper_is_never_overwritten(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path / "home")
    profile = tmp_path / "profile"
    profile.mkdir()
    asset = profile / "wallpaper.png"
    asset.write_bytes(b"new")

    first = save_wallpaper_asset(profile, asset)
    second = save_wallpaper_asset(profile, asset)

    assert first.read_bytes() == b"new"
    assert second.name == "wallpaper-2.png"
    assert second.read_bytes() == b"new"


def test_reject_asset_outside_profile(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path / "home")
    profile = tmp_path / "profile"
    profile.mkdir()
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"outside")

    with pytest.raises(WallpaperError, match="inside the selected profile"):
        save_wallpaper_asset(profile, outside)


def test_reject_unsupported_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path / "home")
    profile = tmp_path / "profile"
    profile.mkdir()
    asset = profile / "script.sh"
    asset.write_text("not a wallpaper")

    with pytest.raises(WallpaperError, match="Supported formats"):
        save_wallpaper_asset(profile, asset)

def test_reject_symlinked_wallpaper(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path / "home")
    profile = tmp_path / "profile"
    profile.mkdir()
    real_asset = profile / "real.png"
    real_asset.write_bytes(b"image")
    linked_asset = profile / "linked.png"
    linked_asset.symlink_to(real_asset)

    with pytest.raises(WallpaperError, match="Symbolic-link"):
        save_wallpaper_asset(profile, linked_asset)
