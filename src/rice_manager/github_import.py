"""Import public GitHub repositories as inert rice-profile files."""

from __future__ import annotations

import io
import json
import stat
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from rice_manager.profile_store import ProfileError, import_profile

_MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
_MAX_EXTRACTED_BYTES = 250 * 1024 * 1024
_MAX_ARCHIVE_FILES = 10_000
_USER_AGENT = "Hyprland-Rice-Manager/0.1"


def _parse_github_url(url: str) -> tuple[str, str, str | None]:
    """Accept https://github.com/owner/repo[/tree/branch] URLs."""
    parsed = urllib.parse.urlsplit(url.strip())
    if parsed.scheme != "https" or parsed.hostname != "github.com":
        raise ProfileError("Enter an HTTPS URL from github.com.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ProfileError("The GitHub URL must not contain credentials, a query, or a fragment.")

    parts = [urllib.parse.unquote(part) for part in parsed.path.strip("/").split("/") if part]
    if len(parts) < 2 or not all(parts[:2]):
        raise ProfileError("Use a repository URL like https://github.com/owner/repository.")
    owner, repository = parts[:2]
    if repository.endswith(".git"):
        repository = repository[:-4]

    branch = None
    if len(parts) > 2:
        if len(parts) < 4 or parts[2] != "tree":
            raise ProfileError("For a branch, use the GitHub URL's /tree/branch form.")
        branch = "/".join(parts[3:])
        if not branch:
            raise ProfileError("The branch name is missing.")
    return owner, repository, branch


def _request(url: str, *, accept: str = "application/vnd.github+json") -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": _USER_AGENT, "Accept": accept},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            data = response.read(_MAX_ARCHIVE_BYTES + 1)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ProfileError("Repository or branch not found. Check that it is public.") from error
        if error.code == 403:
            raise ProfileError("GitHub rate limit reached. Try again later.") from error
        raise ProfileError(f"GitHub returned HTTP {error.code}.") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise ProfileError(f"Could not reach GitHub: {error}") from error

    if len(data) > _MAX_ARCHIVE_BYTES:
        raise ProfileError("The repository archive is larger than the 50 MB import limit.")
    return data


def _extract_archive(archive_data: bytes, destination: Path) -> Path:
    """Extract a GitHub ZIP while rejecting traversal, links, and oversized archives."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(archive_data))
    except (zipfile.BadZipFile, OSError) as error:
        raise ProfileError("GitHub returned an invalid repository archive.") from error

    with archive:
        entries = archive.infolist()
        if len(entries) > _MAX_ARCHIVE_FILES:
            raise ProfileError("The repository contains too many files to import.")

        total_size = 0
        seen_paths: set[str] = set()
        for entry in entries:
            path = PurePosixPath(entry.filename)
            normalized = path.as_posix().rstrip("/")
            mode = entry.external_attr >> 16
            file_type = stat.S_IFMT(mode)
            if (
                not normalized
                or path.is_absolute()
                or ".." in path.parts
                or "\\" in entry.filename
            ):
                raise ProfileError("The archive contains an unsafe file path.")
            if normalized in seen_paths:
                raise ProfileError("The archive contains a duplicate file path.")
            seen_paths.add(normalized)
            if entry.flag_bits & 0x1:
                raise ProfileError("Encrypted repository archives are not supported.")
            if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ProfileError("The archive contains a link or special file.")
            total_size += entry.file_size
            if total_size > _MAX_EXTRACTED_BYTES:
                raise ProfileError("The extracted repository would exceed the 250 MB limit.")

        try:
            for entry in entries:
                relative = PurePosixPath(entry.filename)
                target = destination.joinpath(*relative.parts)
                if entry.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as source, target.open("xb") as output:
                    while chunk := source.read(1024 * 1024):
                        output.write(chunk)
        except (OSError, RuntimeError, zipfile.BadZipFile) as error:
            raise ProfileError("The repository archive could not be safely extracted.") from error

    top_level = [path for path in destination.iterdir()]
    if len(top_level) == 1 and top_level[0].is_dir():
        return top_level[0]
    return destination


def import_github_profile(repository_url: str) -> Path:
    """Download and safely import a public GitHub repository or branch."""
    owner, repository, branch = _parse_github_url(repository_url)
    api_base = (
        "https://api.github.com/repos/"
        f"{urllib.parse.quote(owner, safe='')}/{urllib.parse.quote(repository, safe='')}"
    )

    if branch is None:
        try:
            metadata = json.loads(_request(api_base).decode("utf-8"))
            branch = str(metadata["default_branch"])
        except (KeyError, ValueError, UnicodeDecodeError) as error:
            raise ProfileError("Could not determine the repository's default branch.") from error

    encoded_branch = urllib.parse.quote(branch, safe="")
    archive_url = f"{api_base}/zipball/{encoded_branch}"
    archive_data = _request(
        archive_url,
        accept="application/vnd.github+json, application/zip",
    )

    with tempfile.TemporaryDirectory(prefix="rice-manager-github-") as temporary:
        extracted = _extract_archive(archive_data, Path(temporary))
        if not any(path.is_file() for path in extracted.rglob("*")):
            raise ProfileError("That repository does not contain any files.")
        return import_profile(extracted)
