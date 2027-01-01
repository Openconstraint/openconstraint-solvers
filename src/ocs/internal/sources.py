"""Download and verify pinned archives and read files without unpacking them."""

import hashlib
import os
import shutil
import tarfile
import tempfile
import urllib.request
from collections.abc import Generator
from contextlib import contextmanager
from http.client import HTTPException, HTTPResponse
from io import BufferedReader, BufferedWriter
from pathlib import Path
from typing import IO

from ocs.internal.manifest import Source


class SourceError(RuntimeError):
    """A source could not be downloaded, or is not what the manifest says."""


def _require_https(url: str) -> None:
    if not url.startswith("https://"):
        raise SourceError(f"{url}: sources must use https")


def _sha256(path: Path) -> str:
    file: BufferedReader
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def fetch(source: Source, cache: Path) -> Path:
    """Return the verified source archive, downloading it unless a good copy is cached."""
    return fetch_url(source.url, source.sha256, cache)


def fetch_url(url: str, sha256: str, cache: Path) -> Path:
    """Return the file with this SHA-256, downloading it unless a good copy is cached."""
    path: Path = cache / sha256
    if path.is_file() and _sha256(path) == sha256:
        return path

    _require_https(url)
    cache.mkdir(parents=True, exist_ok=True)
    handle: int
    name: str
    handle, name = tempfile.mkstemp(dir=cache, prefix="download-")
    temporary: Path = Path(name)
    try:
        file: BufferedWriter
        response: HTTPResponse
        with (
            os.fdopen(handle, "wb") as file,
            urllib.request.urlopen(url, timeout=60) as response,
        ):
            shutil.copyfileobj(response, file, 1 << 20)
        actual: str = _sha256(temporary)
        if actual != sha256:
            raise SourceError(f"{url}: expected {sha256}, got {actual}")
        os.replace(temporary, path)
    except (OSError, HTTPException) as error:
        raise SourceError(f"{url}: {error}") from error
    finally:
        temporary.unlink(missing_ok=True)
    return path


@contextmanager
def open_archive(archive: Path) -> Generator[tarfile.TarFile, None, None]:
    try:
        tar: tarfile.TarFile
        with tarfile.open(archive, "r:gz") as tar:
            yield tar
    except (OSError, EOFError, tarfile.TarError) as error:
        raise SourceError(f"{archive}: {error}") from error


def read_files(archive: Path, wanted: set[str]) -> dict[str, bytes]:
    """Read files from the archive. Names leave out its single top directory."""
    found: dict[str, bytes] = {}
    tar: tarfile.TarFile
    with open_archive(archive) as tar:
        member: tarfile.TarInfo
        for member in tar:
            name: str = member.name.partition("/")[2]
            if name in wanted and member.isfile():
                content: IO[bytes] | None = tar.extractfile(member)
                assert content is not None  # a regular file has content
                found[name] = content.read()
    return found
