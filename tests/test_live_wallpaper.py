from __future__ import annotations

import subprocess

import pytest

from rice_manager.live_wallpaper import (
    LiveWallpaperError,
    live_wallpaper_running,
    start_live_wallpaper,
    stop_live_wallpaper,
)


class FakeProcess:
    def __init__(self) -> None:
        self.returncode = None
        self.terminated = False
        self.killed = False

    def poll(self):
        return self.returncode

    def terminate(self) -> None:
        self.terminated = True
        self.returncode = 0

    def wait(self, timeout=None):
        return self.returncode

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9


def make_video(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setattr("pathlib.Path.home", lambda: home)
    library = home / ".local/share/hyprland-rice-manager/wallpapers/live"
    library.mkdir(parents=True)
    video = library / "loop.webm"
    video.write_bytes(b"video")
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-1")
    monkeypatch.setenv("HYPRLAND_INSTANCE_SIGNATURE", "test-instance")
    monkeypatch.setattr("shutil.which", lambda _name: "/usr/bin/mpvpaper")
    return video


def test_start_live_wallpaper_uses_safe_argument_list(tmp_path, monkeypatch) -> None:
    video = make_video(tmp_path, monkeypatch)
    process = FakeProcess()
    calls = []

    def fake_popen(command, **kwargs):
        calls.append((command, kwargs))
        return process

    monkeypatch.setattr("rice_manager.live_wallpaper.subprocess.Popen", fake_popen)

    result = start_live_wallpaper(video)

    assert result is process
    command, kwargs = calls[0]
    assert command == [
        "/usr/bin/mpvpaper",
        "--auto-pause",
        "--mpv-options",
        "no-audio loop-file=inf",
        "ALL",
        str(video),
    ]
    assert kwargs["stdin"] == subprocess.DEVNULL
    assert kwargs["stdout"] == subprocess.DEVNULL
    assert kwargs["stderr"] == subprocess.DEVNULL
    assert live_wallpaper_running(process)


def test_reject_video_outside_managed_library(tmp_path, monkeypatch) -> None:
    make_video(tmp_path, monkeypatch)
    outside = tmp_path / "outside.webm"
    outside.write_bytes(b"video")

    with pytest.raises(LiveWallpaperError, match="Live wallpaper library"):
        start_live_wallpaper(outside)


def test_requires_hyprland_and_wayland(tmp_path, monkeypatch) -> None:
    video = make_video(tmp_path, monkeypatch)
    monkeypatch.delenv("HYPRLAND_INSTANCE_SIGNATURE")

    with pytest.raises(LiveWallpaperError, match="Hyprland"):
        start_live_wallpaper(video)


def test_reports_missing_mpvpaper(tmp_path, monkeypatch) -> None:
    video = make_video(tmp_path, monkeypatch)
    monkeypatch.setattr("shutil.which", lambda _name: None)

    with pytest.raises(LiveWallpaperError, match="mpvpaper is not installed"):
        start_live_wallpaper(video)


def test_stop_only_stops_manager_owned_process() -> None:
    process = FakeProcess()

    assert stop_live_wallpaper(process) is True
    assert process.terminated is True
    assert live_wallpaper_running(process) is False
    assert stop_live_wallpaper(None) is False
