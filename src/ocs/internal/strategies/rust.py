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
from typing import IO

from ocs.internal.manifest import SHA256, Component, LicenseText, Toolchain
from ocs.internal.sources import SourceError, fetch_url, open_archive, read_files

URL: str = "https://static.crates.io/crates/{name}/{name}-{version}.crate"
CRATES_IO: str = "registry+https://github.com/rust-lang/crates.io-index"
DOWNLOADS: int = 8
# The address of one file on GitHub. The repository is its owner and name.
TEXT_URL: str = "https://raw.githubusercontent.com/{repo}/{commit}/{path}"

# Names and versions become parts of paths and URLs.
NAME: re.Pattern[str] = re.compile(r"[A-Za-z0-9_-]+")
VERSION: re.Pattern[str] = re.compile(r"[0-9A-Za-z.+-]+")

# LICENSE, license-mit.txt, COPYING and such.
TEXT_NAME: re.Pattern[str] = re.compile(
    r"(?i)(licen[cs]e|copying|notice|unlicense|copyright)([-_.].*)?"
)
# We ship these texts too, but a notice, a line of copyright or a licence of code from others does
# not license the crate itself.
NOT_OWN_LICENCE: re.Pattern[str] = re.compile(
    r"(?i)(notice|copyright)([-_.].*)?|.*(third|3rd)[-_. ]?party.*"
)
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


@dataclass(frozen=True)
class CrateInfo:
    """What a crate says about itself."""

    expression: str  # empty if it has no licence expression
    commit: str | None  # recorded by cargo when the crate was published
    texts: dict[PurePosixPath, bytes]


@dataclass(frozen=True)
class Rust:
    archives: dict[Crate, Path]
    crate_list: str
    texts: dict[Path, bytes]
    added_texts: tuple[LicenseText, ...]

    def prepare_dependencies(self, dest: Path) -> None:
        """Unpack the checked crates as cargo vendor would."""
        crate: Crate
        archive: Path
        for crate, archive in self.archives.items():
            tar: tarfile.TarFile
            with open_archive(archive) as tar:
                tar.extractall(dest, filter="data")
            checksum: dict[str, object] = {"files": {}, "package": crate.checksum}
            (dest / crate.directory / ".cargo-checksum.json").write_text(json.dumps(checksum))

    def write_notices(self, dest: Path) -> str:
        """Write the linked crates' notices and return their lines for SOURCE."""
        (dest / "CRATES").write_text(self.crate_list, encoding="utf-8")
        path: Path
        text: bytes
        for path, text in self.texts.items():
            target: Path = dest / "crates" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text)
        statement: str = "It also contains Rust crates from https://crates.io, listed in CRATES.\n"
        added: LicenseText
        for added in self.added_texts:
            statement += f"The licence text of {added.crate} {added.version} is {added.path} from\n"
            statement += f"{added.repo} at {added.commit}.\n"
            if added.reason:
                statement += f"{added.reason}\n"
        return statement


def check_dependencies(
    component: Component, archives: dict[str, Path], toolchain: Toolchain, cache: Path
) -> Rust:
    crates: list[Crate] = locked_crates(component, archives)
    names: set[str] = {crate.name for crate in crates}
    problems: list[str] = [
        f"{component.name}: unlinked_crates names {name}, which is not in the lock file"
        for name in component.unlinked_crates
        if name not in names
    ]
    downloads: dict[Crate, Path] = _download(crates, cache)
    lines: list[str] = []
    notices: dict[Path, bytes] = {}
    unused: dict[str, LicenseText] = {text.directory: text for text in component.license_texts}
    crate: Crate
    archive: Path
    for crate, archive in downloads.items():
        info: CrateInfo = _inspect(archive, crate)
        expression: str = info.expression
        texts: dict[PurePosixPath, bytes] = info.texts
        label: str = f"{component.name}: crate {crate.directory}"
        if not expression:
            problems.append(f"{label} has no licence expression")
        elif not allows(expression, toolchain.allowed_licenses):
            problems.append(
                f"{label} has licence {expression}, which the allowlist in toolchains.toml "
                "does not permit"
            )
        if crate.name in component.unlinked_crates:
            continue
        if not any(map(_is_own_licence, texts)):
            added: LicenseText | None = unused.pop(crate.directory, None)
            if added is None:
                problems.append(f"{label} has no licence text")
            elif added.commit != info.commit and added.reason is None:
                problems.append(
                    f"{label}: the licence text is not from the crate's commit, "
                    f"{info.commit or 'which is not recorded'}, so it needs a reason"
                )
            else:
                texts[PurePosixPath(added.path)] = _fetch_text(added, cache)
        lines.append(f"{crate.name} {crate.version} {expression}\n")
        path: PurePosixPath
        text: bytes
        for path, text in texts.items():
            notices[Path(crate.directory, "__".join(path.parts))] = text
    problems += [
        f"{component.name}: license_texts has {directory}, which needs none" for directory in unused
    ]
    if problems:
        raise SourceError("\n".join(problems))
    return Rust(downloads, "".join(lines), notices, component.license_texts)


def _fetch_text(text: LicenseText, cache: Path) -> bytes:
    repo: str = text.repo.removeprefix("https://github.com/")
    url: str = TEXT_URL.format(repo=repo, commit=text.commit, path=text.path)
    return fetch_url(url, text.sha256, cache).read_bytes()


def _read_toml(data: bytes, label: str) -> dict[str, object]:
    try:
        return tomllib.loads(data.decode())
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise SourceError(f"{label}: {error}") from error


def locked_crates(component: Component, archives: dict[str, Path]) -> list[Crate]:
    """Collect registry crates and match each Git repository and commit to one source."""
    git_pins: set[tuple[str, str]] = {(source.repo, source.commit) for source in component.sources}
    crates: dict[str, Crate] = {}
    source: str
    path: str
    for source, path in component.cargo_locks.items():
        files: dict[str, bytes] = read_files(archives[source], {path})
        label: str = f"{component.name}: {path}"
        if path not in files:
            raise SourceError(f"{label} is not in the archive of source {source}")
        packages: object = _read_toml(files[path], label).get("package")
        if not isinstance(packages, list) or not packages:
            raise SourceError(f"{label} has no packages")
        package: object
        for package in packages:
            crate: Crate | None = _registry_crate(package, git_pins, label)
            if crate is None:
                continue
            if crate.directory in crates and crates[crate.directory] != crate:
                raise SourceError(f"{label}: conflicting checksums for {crate.directory}")
            crates[crate.directory] = crate
    return sorted(crates.values(), key=lambda crate: (crate.name, crate.version))


def _registry_crate(package: object, git_pins: set[tuple[str, str]], label: str) -> Crate | None:
    invalid: str = f"{label}: the lock file has a bad entry: {package}"
    if not isinstance(package, dict):
        raise SourceError(invalid)
    name: object = package.get("name")
    version: object = package.get("version")
    origin: object = package.get("source")
    if not (
        isinstance(name, str)
        and NAME.fullmatch(name)
        and isinstance(version, str)
        and VERSION.fullmatch(version)
        and isinstance(origin, str | None)
    ):
        raise SourceError(invalid)
    if origin is None:  # Part of the source itself.
        return None
    crate_label: str = f"{label}: crate {name}-{version}"
    if origin.startswith("git+"):
        location: str
        _: str
        commit: str
        location, _, commit = origin.removeprefix("git+").partition("#")
        repo: str = location.partition("?")[0]  # Cargo adds selectors such as ?branch=main.
        if (repo, commit) not in git_pins:
            raise SourceError(
                f"{crate_label} comes from {origin}, but no [[source]] matches the URL and commit"
            )
        return None
    if origin != CRATES_IO:
        raise SourceError(f"{crate_label} comes from {origin}, which is not crates.io")
    checksum: object = package.get("checksum")
    if not isinstance(checksum, str) or not SHA256.fullmatch(checksum):
        raise SourceError(invalid)
    return Crate(name, version, checksum)


def _download(crates: list[Crate], cache: Path) -> dict[Crate, Path]:
    def get(crate: Crate) -> Path:
        url: str = URL.format(name=crate.name, version=crate.version)
        return fetch_url(url, crate.checksum, cache)

    pool: ThreadPoolExecutor
    with ThreadPoolExecutor(DOWNLOADS) as pool:
        return dict(zip(crates, pool.map(get, crates), strict=True))


def _is_licence_text(path: PurePosixPath) -> bool:
    if path.suffix == ".rs":
        return False
    in_directory: bool = any(part.lower() in TEXT_DIRECTORIES for part in path.parts[:-1])
    return in_directory or bool(TEXT_NAME.fullmatch(path.name))


def _is_own_licence(path: PurePosixPath) -> bool:
    """Whether a text found by _is_licence_text licenses the crate, not code of others inside it."""
    if len(path.parts) > 1 and path.parts[0].lower() not in TEXT_DIRECTORIES:
        return False
    return not any(NOT_OWN_LICENCE.fullmatch(part) for part in path.parts)


def _recorded_commit(data: bytes, label: str) -> str | None:
    try:
        info: object = json.loads(data)
    except ValueError as error:
        raise SourceError(f"{label}: {error}") from error
    git: object = info.get("git") if isinstance(info, dict) else None
    commit: object = git.get("sha1") if isinstance(git, dict) else None
    return commit if isinstance(commit, str) else None


def _inspect(archive: Path, crate: Crate) -> CrateInfo:
    expression: str = ""
    commit: str | None = None
    texts: dict[PurePosixPath, bytes] = {}
    tar: tarfile.TarFile
    with open_archive(archive) as tar:
        member: tarfile.TarInfo
        for member in tar:
            full: PurePosixPath = PurePosixPath(member.name)
            inside: bool = full.parts[:1] == (crate.directory,) and ".." not in full.parts
            if not inside or not (member.isfile() or member.isdir()):
                raise SourceError(f"crate {crate.directory}: invalid archive entry {member.name}")
            if member.isdir():
                continue
            path: PurePosixPath = full.relative_to(crate.directory)
            is_manifest: bool = path == PurePosixPath("Cargo.toml")
            is_vcs_info: bool = path == PurePosixPath(".cargo_vcs_info.json")
            if not is_manifest and not is_vcs_info and not _is_licence_text(path):
                continue
            content: IO[bytes] | None = tar.extractfile(member)
            assert content is not None  # a regular file has content
            if is_manifest:
                manifest: dict[str, object] = _read_toml(content.read(), member.name)
                package: object = manifest.get("package")
                if not isinstance(package, dict):
                    raise SourceError(f"{member.name} has no package table")
                value: object = package.get("license", "")
                expression = value if isinstance(value, str) else ""
            elif is_vcs_info:
                commit = _recorded_commit(content.read(), member.name)
            else:
                texts[path] = content.read()
    return CrateInfo(expression, commit, texts)


def allows(expression: str, allowed: Collection[str]) -> bool:
    """Whether the SPDX expression can be met with allowed licences only."""
    # Cargo once wrote "/" for OR. Read from the end so pop() takes the next token.
    tokens: list[str] = re.findall(r"[()]|[^\s()]+", expression.replace("/", " OR "))[::-1]

    def accept(token: str) -> bool:
        if tokens and tokens[-1] == token:
            tokens.pop()
            return True
        return False

    def identifier() -> str:
        if not tokens or tokens[-1] in {"(", ")", "AND", "OR", "WITH"}:
            raise ValueError
        return tokens.pop()

    def parse_term() -> bool:
        if accept("("):
            inner: bool = parse_or()
            if not accept(")"):
                raise ValueError
            return inner
        license_id: str = identifier()
        if accept("WITH"):
            identifier()  # An exception needs a name, even for an allowed licence.
        return license_id in allowed

    def parse_and() -> bool:
        result: bool = parse_term()
        while accept("AND"):
            operand: bool = parse_term()
            result = result and operand
        return result

    def parse_or() -> bool:
        result: bool = parse_and()
        while accept("OR"):
            operand: bool = parse_and()
            result = result or operand
        return result

    try:
        return parse_or() and not tokens
    except ValueError:
        return False
