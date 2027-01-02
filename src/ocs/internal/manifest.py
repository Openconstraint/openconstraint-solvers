"""Loads and validates component manifests and the toolchain file."""

import re
import sys
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Literal, cast

# The supported platforms, and for each the name that `uname -m` prints, used by the archive.
ARCHIVE_PLATFORMS: dict[str, str] = {"linux-amd64": "linux-x86_64"}

CAPABILITIES: frozenset[str] = frozenset(
    {"all_solutions", "num_solutions", "intermediate_solutions", "float_vars", "set_vars"}
)

COMMIT: re.Pattern[str] = re.compile(r"[0-9a-f]{40}")
SHA256: re.Pattern[str] = re.compile(r"[0-9a-f]{64}")
IMAGE_WITH_DIGEST: re.Pattern[str] = re.compile(r"[^\s@]+@sha256:[0-9a-f]{64}")
NAME: re.Pattern[str] = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # used in paths and image names
VERSION: re.Pattern[str] = re.compile(r"[A-Za-z0-9][A-Za-z0-9._]*")  # used in image tags
# These become parts of a URL.
GITHUB_REPO: re.Pattern[str] = re.compile(r"https://github\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+")
JAR_REPO: re.Pattern[str] = re.compile(
    r"https://(github\.com|bitbucket\.org)/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+"
)
MAVEN_NAME: re.Pattern[str] = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*")
TEXT_PATH: re.Pattern[str] = re.compile(r"[A-Za-z0-9._/-]+")


class ManifestError(ValueError):
    """A manifest is missing something, or holds something it should not."""


@dataclass(frozen=True)
class Source:
    name: str
    repo: str
    ref: str
    commit: str
    url: str
    sha256: str
    license_files: dict[str, str]


@dataclass(frozen=True)
class LicenseText:
    """The licence file in the repository of a crate that does not carry its own."""

    crate: str
    version: str
    repo: str
    commit: str
    path: str
    sha256: str
    reason: str | None  # needed if the commit is not the one that the crate was made from

    @property
    def directory(self) -> str:
        return f"{self.crate}-{self.version}"


@dataclass(frozen=True)
class Jar:
    """A jar from Maven Central. Most carry no licence text, so it comes from the repository."""

    group: str
    artifact: str
    version: str
    classifier: str | None
    sha256: str
    license: str  # an SPDX expression
    repo: str
    commit: str
    license_files: dict[str, str]
    build_only: bool  # not in our package, so it gets no notice
    reason: str | None  # needed if the commit is not the one that the release was made from

    @property
    def file_name(self) -> str:
        classifier: str = f"-{self.classifier}" if self.classifier else ""
        return f"{self.artifact}-{self.version}{classifier}.jar"


@dataclass(frozen=True)
class Solver:
    id: str
    capabilities: frozenset[str]
    time_limit_grace: float


@dataclass(frozen=True)
class Component:
    name: str
    version: str
    build_system: Literal["native", "rust", "java"]
    licenses: tuple[str, ...]
    needs: tuple[str, ...]
    sources: tuple[Source, ...]
    cargo_locks: dict[str, str]  # source name to lock file path in its archive
    unlinked_crates: tuple[str, ...]  # crates of a lock file that are not in our binaries
    license_texts: tuple[LicenseText, ...]  # for linked crates that carry no licence text
    jars: tuple[Jar, ...]
    solver: Solver | None
    dir: Path


@dataclass(frozen=True)
class Toolchain:
    build_image: str
    base_image: str
    platform: str
    cpu_baseline: str
    allowed_licenses: frozenset[str]


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ManifestError(message)


def _read(path: Path) -> dict[str, object]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ManifestError(f"{path}: {error}") from error


def _check_keys(
    table: dict[str, object], required: set[str], optional: set[str], where: str
) -> None:
    missing: list[str] = sorted(required - table.keys())
    unknown: list[str] = sorted(table.keys() - required - optional)
    _check(not missing, f"{where}: missing {', '.join(missing)}")
    _check(not unknown, f"{where}: unknown key {', '.join(unknown)}")


def _text(
    table: dict[str, object], key: str, where: str, pattern: re.Pattern[str] | None = None
) -> str:
    value: object = table[key]
    if (
        not isinstance(value, str)
        or not value.strip()
        or (pattern and not pattern.fullmatch(value))
    ):
        raise ManifestError(f"{where}: {key} is not valid: {value!r}")
    return value


def _texts(table: dict[str, object], key: str, where: str) -> tuple[str, ...]:
    value: object = table.get(key, [])
    valid: bool = isinstance(value, list) and all(isinstance(item, str) and item for item in value)
    _check(valid, f"{where}: {key} must be a list of strings")
    return tuple(cast(list[str], value))


def _https_url(table: dict[str, object], key: str, where: str) -> str:
    url: str = _text(table, key, where)
    _check(url.startswith("https://"), f"{where}: {key} must start with https://")
    return url


def _license_files(table: dict[str, object], where: str) -> dict[str, str]:
    files: object = table["license_files"]
    if not isinstance(files, dict) or not files:
        raise ManifestError(f"{where}: license_files must be a non-empty table")
    return {path: _text(files, path, f"{where}: license_files", SHA256) for path in files}


def _load_source(table: dict[str, object], where: str) -> Source:
    required: set[str] = {"name", "repo", "ref", "commit", "url", "sha256", "license_files"}
    _check_keys(table, required, set(), where)
    name: str = _text(table, "name", where, NAME)
    where = f"{where} {name}"
    repo: str = _https_url(table, "repo", where)
    url: str = _https_url(table, "url", where)
    return Source(
        name=name,
        repo=repo,
        ref=_text(table, "ref", where),
        commit=_text(table, "commit", where, COMMIT),
        url=url,
        sha256=_text(table, "sha256", where, SHA256),
        license_files=_license_files(table, where),
    )


def _load_sources(tables: object, where: str) -> tuple[Source, ...]:
    if not isinstance(tables, list) or not tables:
        raise ManifestError(f"{where}: needs at least one [[source]]")
    sources: dict[str, Source] = {}
    table: object
    for table in tables:
        if not isinstance(table, dict):
            raise ManifestError(f"{where}: each source must be a table")
        source: Source = _load_source(table, f"{where}: source")
        _check(source.name not in sources, f"{where}: source {source.name} is there twice")
        sources[source.name] = source
    return tuple(sources.values())


def _is_relative(path: str) -> bool:
    return not any(part in {"", ".", ".."} for part in path.split("/"))


def _load_license_texts(tables: object, where: str) -> tuple[LicenseText, ...]:
    if not isinstance(tables, list):
        raise ManifestError(f"{where} must be a list of tables")
    texts: dict[str, LicenseText] = {}
    table: object
    for table in tables:
        if not isinstance(table, dict):
            raise ManifestError(f"{where} must be a list of tables")
        required: set[str] = {"crate", "version", "repo", "commit", "path", "sha256"}
        _check_keys(table, required, {"reason"}, where)
        text: LicenseText = LicenseText(
            crate=_text(table, "crate", where),
            version=_text(table, "version", where),
            repo=_text(table, "repo", where, GITHUB_REPO),
            commit=_text(table, "commit", where, COMMIT),
            path=_text(table, "path", where, TEXT_PATH),
            sha256=_text(table, "sha256", where, SHA256),
            reason=_text(table, "reason", where) if "reason" in table else None,
        )
        _check(_is_relative(text.path), f"{where}: invalid path {text.path!r}")
        _check(text.directory not in texts, f"{where}: {text.directory} is there twice")
        texts[text.directory] = text
    return tuple(texts.values())


def _load_rust(
    table: object, sources: tuple[Source, ...], where: str
) -> tuple[dict[str, str], tuple[str, ...], tuple[LicenseText, ...]]:
    if not isinstance(table, dict):
        raise ManifestError(f"{where}: rust must be a table")
    _check_keys(table, {"cargo_locks"}, {"unlinked_crates", "license_texts"}, f"{where}: rust")
    locks: object = table["cargo_locks"]
    if not isinstance(locks, dict) or not locks:
        raise ManifestError(f"{where}: rust.cargo_locks must be a non-empty table")
    names: set[str] = {source.name for source in sources}
    cargo_locks: dict[str, str] = {}
    name: str
    for name in locks:
        _check(name in names, f"{where}: rust.cargo_locks names unknown source {name!r}")
        path: str = _text(locks, name, f"{where}: rust.cargo_locks")
        if not _is_relative(path):
            raise ManifestError(f"{where}: invalid Cargo lock path {path!r} for {name}")
        cargo_locks[name] = path
    return (
        cargo_locks,
        _texts(table, "unlinked_crates", f"{where}: rust"),
        _load_license_texts(table.get("license_texts", []), f"{where}: rust.license_texts"),
    )


def _load_jar(table: dict[str, object], where: str) -> Jar:
    required: set[str] = {"group", "artifact", "version", "sha256", "license", "repo", "commit"}
    required.add("license_files")
    _check_keys(table, required, {"classifier", "build_only", "reason"}, where)
    where = f"{where} {_text(table, 'artifact', where, MAVEN_NAME)}"
    license_files: dict[str, str] = _license_files(table, where)
    path: str
    for path in license_files:
        valid: bool = bool(TEXT_PATH.fullmatch(path)) and _is_relative(path)
        _check(valid, f"{where}: invalid path {path!r}")
    build_only: object = table.get("build_only", False)
    if not isinstance(build_only, bool):
        raise ManifestError(f"{where}: build_only must be true or false")
    has_classifier: bool = "classifier" in table
    return Jar(
        group=_text(table, "group", where, MAVEN_NAME),
        artifact=_text(table, "artifact", where, MAVEN_NAME),
        version=_text(table, "version", where, MAVEN_NAME),
        classifier=_text(table, "classifier", where, MAVEN_NAME) if has_classifier else None,
        sha256=_text(table, "sha256", where, SHA256),
        license=_text(table, "license", where),
        repo=_text(table, "repo", where, JAR_REPO),
        commit=_text(table, "commit", where, COMMIT),
        license_files=license_files,
        build_only=build_only,
        reason=_text(table, "reason", where) if "reason" in table else None,
    )


def _load_java(table: object, where: str) -> tuple[Jar, ...]:
    if not isinstance(table, dict):
        raise ManifestError(f"{where}: java must be a table")
    _check_keys(table, {"jars"}, set(), f"{where}: java")
    tables: object = table["jars"]
    if not isinstance(tables, list) or not tables:
        raise ManifestError(f"{where}: needs at least one [[java.jars]]")
    jars: dict[str, Jar] = {}
    entry: object
    for entry in tables:
        if not isinstance(entry, dict):
            raise ManifestError(f"{where}: each of java.jars must be a table")
        jar: Jar = _load_jar(entry, f"{where}: jar")
        _check(jar.file_name not in jars, f"{where}: jar {jar.file_name} is there twice")
        jars[jar.file_name] = jar
    return tuple(jars.values())


def _load_solver(table: object, where: str) -> Solver:
    if not isinstance(table, dict):
        raise ManifestError(f"{where} must be a table")
    _check_keys(table, {"id", "capabilities"}, {"time_limit_grace"}, where)
    capabilities: frozenset[str] = frozenset(_texts(table, "capabilities", where))
    unknown: list[str] = sorted(capabilities - CAPABILITIES)
    _check(not unknown, f"{where}: unknown capability {', '.join(unknown)}")
    grace: object = table.get("time_limit_grace", 5.0)
    # The range check is false for nan and inf, and for an integer too large for float() below.
    if (
        isinstance(grace, bool)
        or not isinstance(grace, int | float)
        or not 0 < grace <= sys.float_info.max
    ):
        raise ManifestError(
            f"{where}: time_limit_grace must be a finite, positive number of seconds"
        )
    return Solver(_text(table, "id", where), capabilities, float(grace))


def load_component(component_dir: Path) -> Component:
    path: Path = component_dir / "component.toml"
    where: str = str(path)
    _check(bool(NAME.fullmatch(component_dir.name)), f"{where}: invalid component directory name")
    raw: dict[str, object] = _read(path)
    _check_keys(raw, {"version", "licenses"}, {"needs", "solver", "build_system"}, where)
    build_system: str = _text(raw, "build_system", where) if "build_system" in raw else "native"
    if build_system not in ("native", "rust", "java"):
        raise ManifestError(f"{where}: unknown build_system {build_system!r}")
    licenses: tuple[str, ...] = _texts(raw, "licenses", where)
    _check(bool(licenses), f"{where}: licenses must not be empty")

    lock_path: Path = component_dir / "sources.lock.toml"
    lock: dict[str, object] = _read(lock_path)
    required: set[str] = {"source"} if build_system == "native" else {"source", build_system}
    _check_keys(lock, required, set(), str(lock_path))
    sources: tuple[Source, ...] = _load_sources(lock["source"], str(lock_path))
    cargo_locks: dict[str, str] = {}
    unlinked: tuple[str, ...] = ()
    license_texts: tuple[LicenseText, ...] = ()
    if build_system == "rust":
        cargo_locks, unlinked, license_texts = _load_rust(lock["rust"], sources, str(lock_path))
    jars: tuple[Jar, ...] = ()
    if build_system == "java":
        jars = _load_java(lock["java"], str(lock_path))

    return Component(
        name=component_dir.name,
        version=_text(raw, "version", where, VERSION),
        build_system=build_system,
        licenses=licenses,
        needs=_texts(raw, "needs", where),
        sources=sources,
        cargo_locks=cargo_locks,
        unlinked_crates=unlinked,
        license_texts=license_texts,
        jars=jars,
        solver=_load_solver(raw["solver"], f"{where}: solver") if "solver" in raw else None,
        dir=component_dir,
    )


def load_components(root: Path) -> dict[str, Component]:
    """Load every root/*/component.toml, and check that `needs` can be satisfied."""
    components: dict[str, Component] = {
        path.parent.name: load_component(path.parent)
        for path in sorted(root.glob("*/component.toml"))
    }
    build_order(components, components)
    return components


def build_order(components: dict[str, Component], names: Iterable[str]) -> list[str]:
    """Return the names and everything they need, needs first."""
    graph: dict[str, tuple[str, ...]] = {}
    waiting: list[str] = sorted(names)
    while waiting:
        name: str = waiting.pop()
        if name in graph:
            continue
        _check(name in components, f"unknown component {name!r}")
        graph[name] = components[name].needs
        need: str
        for need in graph[name]:
            _check(need in components, f"{name}: needs unknown component {need!r}")
        waiting.extend(graph[name])
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as error:
        raise ManifestError(f"components need each other in a cycle: {error.args[1]}") from error


def _image(table: dict[str, object], key: str, where: str) -> str:
    image: str = _text(table, key, where)
    _check(
        bool(IMAGE_WITH_DIGEST.fullmatch(image)),
        f"{where}: {key} needs a digest (name@sha256:...), got {image!r}",
    )
    return image


def load_toolchain(path: Path) -> Toolchain:
    where: str = str(path)
    raw: dict[str, object] = _read(path)
    images: set[str] = {"build_image", "base_image"}
    _check_keys(raw, images | {"platform", "cpu_baseline", "allowed_licenses"}, set(), where)
    platform: str = _text(raw, "platform", where)
    _check(
        platform in ARCHIVE_PLATFORMS,
        f"{where}: platform {platform!r} is not supported, "
        f"use one of: {', '.join(ARCHIVE_PLATFORMS)}",
    )
    return Toolchain(
        base_image=_image(raw, "base_image", where),
        build_image=_image(raw, "build_image", where),
        platform=platform,
        cpu_baseline=_text(raw, "cpu_baseline", where),
        allowed_licenses=frozenset(_texts(raw, "allowed_licenses", where)),
    )
