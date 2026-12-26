from __future__ import annotations

import io
import zipfile

import pytest

from rice_manager.github_import import _extract_archive, _parse_github_url
from rice_manager.profile_store import ProfileError


def test_parse_repository_url() -> None:
    assert _parse_github_url("https://github.com/example/my-rice") == (
        "example",
        "my-rice",
        None,
    )


def test_parse_branch_url_with_slashes() -> None:
    assert _parse_github_url(
        "https://github.com/example/my-rice/tree/feature/new-panel"
    ) == ("example", "my-rice", "feature/new-panel")


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/example/rice",
        "https://notgithub.com/example/rice",
        "https://github.com/example",
        "https://github.com/example/rice?download=1",
    ],
)
def test_reject_invalid_repository_urls(url: str) -> None:
    with pytest.raises(ProfileError):
        _parse_github_url(url)


def _zip_with_file(filename: str, content: bytes = b"hello") -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(filename, content)
    return buffer.getvalue()


def test_extract_valid_repository_archive(tmp_path) -> None:
    root = _extract_archive(
        _zip_with_file("example-rice-main/hypr/hyprland.conf"),
        tmp_path,
    )
    assert (root / "hypr" / "hyprland.conf").read_bytes() == b"hello"


def test_reject_archive_path_traversal(tmp_path) -> None:
    with pytest.raises(ProfileError, match="unsafe file path"):
        _extract_archive(_zip_with_file("../outside.txt"), tmp_path)

def test_reject_duplicate_archive_paths(tmp_path) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("example-rice-main/config.conf", "first")
        archive.writestr("example-rice-main/config.conf", "second")

    with pytest.raises(ProfileError, match="duplicate file path"):
        _extract_archive(buffer.getvalue(), tmp_path)

