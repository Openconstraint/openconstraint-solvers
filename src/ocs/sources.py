"""Downloads pinned sources and checks their licence files."""

import hashlib
import os
import shutil
import tarfile
import tempfile
import urllib.request
from http.client import HTTPException
from pathlib import Path

from ocs.manifest import Component, Source, Toolchain


class SourceError(RuntimeError):
    """A source could not be downloaded, or is not what the manifest says."""


def _require_https(url: str) -> None:
    if not url.startswith("https://"):
        raise SourceError(f"{url}: sources must use https")


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def fetch(source: Source, cache: Path) -> Path:
    """Return the verified source archive, downloading it unless a good copy is cached."""
    path = cache / source.sha256
    if path.is_file() and _sha256(path) == source.sha256:
        return path

    _require_https(source.url)
    cache.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=cache, prefix="download-")
    temporary = Path(name)
    try:
        with (
            os.fdopen(handle, "wb") as file,
            urllib.request.urlopen(source.url, timeout=60) as response,
        ):
            shutil.copyfileobj(response, file, 1 << 20)
        actual = _sha256(temporary)
        if actual != source.sha256:
            raise SourceError(f"{source.url}: expected {source.sha256}, got {actual}")
        os.replace(temporary, path)
    except (OSError, HTTPException) as error:
        raise SourceError(f"{source.url}: {error}") from error
    finally:
        temporary.unlink(missing_ok=True)
    return path


def _read_files(archive: Path, wanted: set[str]) -> dict[str, bytes]:
    """Read files from the archive. Names leave out its single top directory."""
    found = {}
    try:
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar:
                name = member.name.partition("/")[2]
                if name in wanted and member.isfile():
                    found[name] = tar.extractfile(member).read()
    except (OSError, EOFError, tarfile.TarError) as error:
        raise SourceError(f"{archive}: {error}") from error
    return found


def extract_licenses(component: Component, cache: Path, dest: Path) -> None:
    """Write the component's licence files to dest/<component>, after checking every hash."""
    problems = []
    texts: dict[Path, bytes] = {}
    for source in component.sources:
        found = _read_files(fetch(source, cache), set(source.license_files))
        for path, expected in source.license_files.items():
            where = f"{component.name}: licence file {path} of source {source.name}"
            if path not in found:
                problems.append(f"{where} is not in the archive")
                continue
            actual = hashlib.sha256(found[path]).hexdigest()
            if actual != expected:
                problems.append(f"{where} has changed: expected {expected}, got {actual}")
            texts[Path(source.name, path.replace("/", "__"))] = found[path]
    if problems:
        raise SourceError("\n".join(problems))

    target = dest / component.name
    target.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        (target / name).parent.mkdir(exist_ok=True)
        (target / name).write_bytes(text)
    notice = component.dir / "NOTICE"
    if notice.is_file():
        shutil.copyfile(notice, target / "NOTICE")


def license_problems(component: Component, toolchain: Toolchain) -> list[str]:
    """Return the reasons why the component must not be published. Empty means it may be."""
    problems = [
        f"{component.name}: licence {license} is not on the allowlist in toolchains.toml"
        for license in component.licenses
        if license not in toolchain.allowed_licenses
    ]
    problems += [
        f"{component.name}: source {source.name} has no licence file"
        for source in component.sources
        if not source.license_files
    ]
    return problems
