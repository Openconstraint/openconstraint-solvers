"""Downloads pinned sources and checks their licence files."""

import hashlib
import os
import shutil
import tarfile
import tempfile
import urllib.request
from http.client import HTTPException, HTTPResponse
from io import BufferedReader, BufferedWriter
from pathlib import Path
from typing import IO

from ocs.manifest import Component, Source, Toolchain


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


def read_files(archive: Path, wanted: set[str]) -> dict[str, bytes]:
    """Read files from the archive. Names leave out its single top directory."""
    found: dict[str, bytes] = {}
    try:
        tar: tarfile.TarFile
        with tarfile.open(archive, "r:gz") as tar:
            member: tarfile.TarInfo
            for member in tar:
                name: str = member.name.partition("/")[2]
                if name in wanted and member.isfile():
                    content: IO[bytes] | None = tar.extractfile(member)
                    assert content is not None  # a regular file has content
                    found[name] = content.read()
    except (OSError, EOFError, tarfile.TarError) as error:
        raise SourceError(f"{archive}: {error}") from error
    return found


def source_statement(component: Component) -> str:
    """Say where the source code is, as the EPL and the MPL ask of anyone who ships binaries."""
    name: str = f"{component.name} {component.version}"
    text: str = f"{name} was built from the source code listed here. The source code is available\n"
    text += f"under the same licences: {', '.join(component.licenses)}."
    text += " Their texts are next to this file.\n"
    if any(source.cargo_lock for source in component.sources):
        text += "It also contains Rust crates from https://crates.io, listed in CRATES.\n"
    if any(source.license_exception for source in component.sources):
        text += 'This does not apply to sources marked "licence: none".\n'
    source: Source
    for source in component.sources:
        text += f"\n{source.name} {source.ref}\n"
        text += f"  project: {source.repo}\n"
        text += f"  commit:  {source.commit}\n"
        text += f"  archive: {source.url}\n"
        text += f"  sha256:  {source.sha256}\n"
        if source.license_exception:
            text += f"  licence: none ({source.license_exception})\n"
    return text


def extract_licenses(component: Component, cache: Path, dest: Path) -> None:
    """Write the licence files and the source statement to dest/<component>.

    Every licence file is compared with the hash in the manifest first.
    """
    problems: list[str] = []
    texts: dict[Path, bytes] = {}
    source: Source
    for source in component.sources:
        found: dict[str, bytes] = read_files(fetch(source, cache), set(source.license_files))
        path: str
        expected: str
        for path, expected in source.license_files.items():
            where: str = f"{component.name}: licence file {path} of source {source.name}"
            if path not in found:
                problems.append(f"{where} is not in the archive")
                continue
            actual: str = hashlib.sha256(found[path]).hexdigest()
            if actual != expected:
                problems.append(f"{where} has changed: expected {expected}, got {actual}")
            texts[Path(source.name, path.replace("/", "__"))] = found[path]
    if problems:
        raise SourceError("\n".join(problems))

    target: Path = dest / component.name
    target.mkdir(parents=True, exist_ok=True)
    name: Path
    text: bytes
    for name, text in texts.items():
        (target / name).parent.mkdir(exist_ok=True)
        (target / name).write_bytes(text)
    (target / "SOURCE").write_text(source_statement(component), encoding="utf-8")
    notice: Path = component.dir / "NOTICE"
    if notice.is_file():
        shutil.copyfile(notice, target / "NOTICE")


def license_problems(component: Component, toolchain: Toolchain) -> list[str]:
    """Return the reasons why the component must not be published. Empty means it may be."""
    problems: list[str] = [
        f"{component.name}: licence {license} is not on the allowlist in toolchains.toml"
        for license in component.licenses
        if license not in toolchain.allowed_licenses
    ]
    problems += [
        f"{component.name}: source {source.name} has no licence file"
        for source in component.sources
        if not source.license_files and not source.license_exception
    ]
    return problems
