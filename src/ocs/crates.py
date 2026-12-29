"""Downloads the crates of a Cargo.lock, vendors them and collects their licences.

The lock file lies in a source archive that we pin by SHA-256, and holds a SHA-256 for every crate.
So the crates are pinned too.
"""

import json
import re
import tarfile
import tomllib
from collections.abc import Collection
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import IO, cast

from ocs.manifest import SHA256, Component, Source, Toolchain
from ocs.sources import SourceError, fetch, fetch_url, read_files

URL: str = "https://static.crates.io/crates/{name}/{name}-{version}.crate"
CRATES_IO: str = "registry+https://github.com/rust-lang/crates.io-index"
DOWNLOADS: int = 8

# Names and versions become parts of paths and URLs.
NAME: re.Pattern[str] = re.compile(r"[A-Za-z0-9_-]+")
VERSION: re.Pattern[str] = re.compile(r"[0-9A-Za-z.+-]+")

# LICENSE, license-mit.txt, COPYING and such.
TEXT_NAME: re.Pattern[str] = re.compile(
    r"(?i)(licen[cs]e|copying|notice|unlicense|copyright)([-_.].*)?"
)
# A notice or a line of copyright goes with the texts that we ship, but it is no licence.
LICENCE_NAME: re.Pattern[str] = re.compile(r"(?i)(licen[cs]e|copying|unlicense)([-_.].*)?")
# The REUSE specification puts the texts into such a directory, with names such as MIT.txt.
TEXT_DIRECTORIES: frozenset[str] = frozenset({"licenses", "licences"})


@dataclass(frozen=True)
class Crate:
    name: str
    version: str
    checksum: str

    @property
    def directory(self) -> str:
        return f"{self.name}-{self.version}"


def _lock_packages(
    component: Component, source: Source, path: str, cache: Path
) -> list[dict[str, str]]:
    found: dict[str, bytes] = read_files(fetch(source, cache), {path})
    where: str = f"{component.name}: {path}"
    if path not in found:
        raise SourceError(f"{where} is not in the archive of source {source.name}")
    try:
        lock: dict[str, object] = tomllib.loads(found[path].decode())
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise SourceError(f"{where}: {error}") from error
    return cast(list[dict[str, str]], lock.get("package", []))


def locked_crates(component: Component, cache: Path) -> list[Crate]:
    """The packages from crates.io in the lock files of the component's sources.

    A package without an origin is part of the source itself. A git dependency must be a source of
    the component, which the recipe then puts in its place.
    """
    commits: set[str] = {source.commit for source in component.sources}
    crates: set[Crate] = set()
    source: Source
    package: dict[str, str]
    for source in component.sources:
        path: str | None = component.cargo_locks.get(source.name)
        if path is None:
            continue
        for package in _lock_packages(component, source, path, cache):
            origin: str | None = package.get("source")
            if origin is None:
                continue
            name: str = package.get("name", "")
            version: str = package.get("version", "")
            where: str = f"{component.name}: crate {name}-{version}"
            if origin.startswith("git+"):
                if origin.rpartition("#")[2] not in commits:
                    raise SourceError(
                        f"{where} comes from {origin}, and no [[source]] has that commit"
                    )
                continue
            if origin != CRATES_IO:
                raise SourceError(f"{where} comes from {origin}, which is not crates.io")
            checksum: str = package.get("checksum", "")
            if not (
                NAME.fullmatch(name) and VERSION.fullmatch(version) and SHA256.fullmatch(checksum)
            ):
                raise SourceError(f"{component.name}: the lock file has a bad entry: {package}")
            crates.add(Crate(name, version, checksum))
    return sorted(crates, key=lambda crate: (crate.name, crate.version))


def _download(component: Component, cache: Path) -> list[tuple[Crate, Path]]:
    crates: list[Crate] = locked_crates(component, cache)

    def get(crate: Crate) -> Path:
        url: str = URL.format(name=crate.name, version=crate.version)
        return fetch_url(url, crate.checksum, cache)

    pool: ThreadPoolExecutor
    with ThreadPoolExecutor(DOWNLOADS) as pool:
        return list(zip(crates, pool.map(get, crates), strict=True))


def vendor(component: Component, cache: Path, dest: Path) -> None:
    """Unpack the crates into dest, as `cargo vendor` would."""
    crate: Crate
    archive: Path
    for crate, archive in _download(component, cache):
        tar: tarfile.TarFile
        with tarfile.open(archive, "r:gz") as tar:
            member: tarfile.TarInfo
            for member in tar.getmembers():
                parts: tuple[str, ...] = PurePosixPath(member.name).parts
                inside: bool = parts[:1] == (crate.directory,) and ".." not in parts
                if not inside or not (member.isfile() or member.isdir()):
                    raise SourceError(
                        f"{component.name}: crate {crate.directory} has {member.name}, which is "
                        "not a file in its directory"
                    )
            tar.extractall(dest, filter="data")
        checksum: dict[str, object] = {"files": {}, "package": crate.checksum}
        (dest / crate.directory / ".cargo-checksum.json").write_text(json.dumps(checksum))


def _is_licence_text(path: PurePosixPath) -> bool:
    if path.suffix == ".rs":
        return False
    in_directory: bool = any(part.lower() in TEXT_DIRECTORIES for part in path.parts[:-1])
    return in_directory or bool(TEXT_NAME.fullmatch(path.name))


def _is_own_licence(path: PurePosixPath) -> bool:
    """Whether the text licenses the crate, and not code of others inside it."""
    if len(path.parts) > 1:
        return path.parts[0].lower() in TEXT_DIRECTORIES
    return bool(LICENCE_NAME.fullmatch(path.name))


def _inspect(archive: Path, crate: Crate) -> tuple[str, dict[PurePosixPath, bytes]]:
    """The crate's licence expression, empty if it has none, and its licence texts."""
    expression: str = ""
    texts: dict[PurePosixPath, bytes] = {}
    tar: tarfile.TarFile
    with tarfile.open(archive, "r:gz") as tar:
        member: tarfile.TarInfo
        for member in tar:
            full: PurePosixPath = PurePosixPath(member.name)
            if not member.isfile() or full.parts[:1] != (crate.directory,):
                continue
            path: PurePosixPath = full.relative_to(crate.directory)
            if path != PurePosixPath("Cargo.toml") and not _is_licence_text(path):
                continue
            content: IO[bytes] | None = tar.extractfile(member)
            assert content is not None  # a regular file has content
            if path == PurePosixPath("Cargo.toml"):
                manifest: dict[str, object] = tomllib.loads(content.read().decode())
                package: dict[str, object] = cast(dict[str, object], manifest.get("package", {}))
                value: object = package.get("license", "")
                expression = value if isinstance(value, str) else ""
            else:
                texts[path] = content.read()
    return expression, texts


def allows(expression: str, allowed: Collection[str]) -> bool:
    """Whether the SPDX expression can be met with allowed licences only."""
    # Cargo once wrote "/" for OR. The last token is the next one.
    tokens: list[str] = re.findall(r"[()]|[^\s()]+", expression.replace("/", " OR "))[::-1]

    def one() -> bool:
        if not tokens or tokens[-1] in {")", "AND", "OR", "WITH"}:
            raise ValueError
        token: str = tokens.pop()
        if token == "(":
            inner: bool = either()
            if not tokens or tokens.pop() != ")":
                raise ValueError
            return inner
        if tokens[-1:] == ["WITH"]:  # an exception only adds permissions
            tokens.pop()
            if not tokens:
                raise ValueError
            tokens.pop()
        return token in allowed

    def both() -> bool:
        result: bool = one()
        while tokens[-1:] == ["AND"]:
            tokens.pop()
            result = one() and result  # one() first: it must read its tokens
        return result

    def either() -> bool:
        result: bool = both()
        while tokens[-1:] == ["OR"]:
            tokens.pop()
            result = both() or result
        return result

    try:
        allowed_one: bool = either()
    except ValueError:
        return False
    return allowed_one and not tokens


def crate_problems(component: Component, toolchain: Toolchain, cache: Path) -> list[str]:
    """Return why the component's crates must not be built in. Empty means they may be."""
    crates: list[tuple[Crate, Path]] = _download(component, cache)
    names: set[str] = {crate.name for crate, _ in crates}
    problems: list[str] = [
        f"{component.name}: unlinked_crates names {name}, which is not in the lock file"
        for name in component.unlinked_crates
        if name not in names
    ]
    crate: Crate
    archive: Path
    for crate, archive in crates:
        expression: str
        texts: dict[PurePosixPath, bytes]
        expression, texts = _inspect(archive, crate)
        where: str = f"{component.name}: crate {crate.directory}"
        if not expression:
            problems.append(f"{where} has no licence expression")
        elif not allows(expression, toolchain.allowed_licenses):
            problems.append(
                f"{where} has licence {expression}, which the allowlist in toolchains.toml "
                "does not permit"
            )
        if crate.name not in component.unlinked_crates and not any(map(_is_own_licence, texts)):
            problems.append(f"{where} has no licence text")
    return problems


def write_crate_licenses(component: Component, cache: Path, dest: Path) -> None:
    """Write dest/CRATES and the texts to dest/crates, for the crates that we link."""
    if component.build_system != "rust":
        return
    lines: list[str] = []
    crate: Crate
    archive: Path
    for crate, archive in _download(component, cache):
        if crate.name in component.unlinked_crates:
            continue
        expression: str
        texts: dict[PurePosixPath, bytes]
        expression, texts = _inspect(archive, crate)
        lines.append(f"{crate.name} {crate.version} {expression}\n")
        directory: Path = dest / "crates" / crate.directory
        directory.mkdir(parents=True, exist_ok=True)
        path: PurePosixPath
        text: bytes
        for path, text in texts.items():
            (directory / "__".join(path.parts)).write_bytes(text)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "CRATES").write_text("".join(lines), encoding="utf-8")
