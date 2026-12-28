"""Loads and validates component manifests and the toolchain file."""

import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import cast

CAPABILITIES: frozenset[str] = frozenset(
    {"all_solutions", "num_solutions", "intermediate_solutions", "float_vars", "set_vars"}
)

COMMIT: re.Pattern[str] = re.compile(r"[0-9a-f]{40}")
SHA256: re.Pattern[str] = re.compile(r"[0-9a-f]{64}")
IMAGE_WITH_DIGEST: re.Pattern[str] = re.compile(r"[^\s@]+@sha256:[0-9a-f]{64}")
NAME: re.Pattern[str] = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # used in paths and image names
VERSION: re.Pattern[str] = re.compile(r"[A-Za-z0-9][A-Za-z0-9._]*")  # used in image tags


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
    license_exception: str | None  # why we ship it without a licence, see AGENTS.md
    cargo_lock: str | None  # the path of its lock file in the archive, for Rust crates


@dataclass(frozen=True)
class Solver:
    id: str
    capabilities: frozenset[str]
    time_limit_grace: float


@dataclass(frozen=True)
class Component:
    name: str
    version: str
    licenses: tuple[str, ...]
    needs: tuple[str, ...]
    sources: tuple[Source, ...]
    unlinked_crates: tuple[str, ...]  # crates of a lock file that are not in our binaries
    solver: Solver | None
    dir: Path
    raw: dict[str, object]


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
    if not isinstance(value, str) or not value or (pattern and not pattern.fullmatch(value)):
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


def _load_source(table: dict[str, object], where: str) -> Source:
    required: set[str] = {"name", "repo", "ref", "commit", "url", "sha256"}
    _check_keys(table, required, {"license_files", "license_exception", "cargo_lock"}, where)
    name: str = _text(table, "name", where, NAME)
    where = f"{where} {name}"
    repo: str = _https_url(table, "repo", where)
    url: str = _https_url(table, "url", where)
    license_files: object = table.get("license_files", {})
    if not isinstance(license_files, dict):
        raise ManifestError(f"{where}: license_files must be a table")
    hashes: dict[str, str] = {}
    path: str
    for path in license_files:
        hashes[path] = _text(license_files, path, f"{where}: license_files", SHA256)
    exception: str | None = None
    if "license_exception" in table:
        exception = _text(table, "license_exception", where)
        _check(not hashes, f"{where}: license_exception does not go with license_files")
    cargo_lock: str | None = None
    if "cargo_lock" in table:
        cargo_lock = _text(table, "cargo_lock", where)
    return Source(
        name=name,
        repo=repo,
        ref=_text(table, "ref", where),
        commit=_text(table, "commit", where, COMMIT),
        url=url,
        sha256=_text(table, "sha256", where, SHA256),
        license_files=hashes,
        license_exception=exception,
        cargo_lock=cargo_lock,
    )


def _load_solver(table: object, where: str) -> Solver:
    if not isinstance(table, dict):
        raise ManifestError(f"{where} must be a table")
    _check_keys(table, {"id", "capabilities"}, {"time_limit_grace"}, where)
    capabilities: frozenset[str] = frozenset(_texts(table, "capabilities", where))
    unknown: list[str] = sorted(capabilities - CAPABILITIES)
    _check(not unknown, f"{where}: unknown capability {', '.join(unknown)}")
    grace: object = table.get("time_limit_grace", 5.0)
    # "not grace > 0" rather than "grace <= 0": TOML has nan, which is neither.
    if isinstance(grace, bool) or not isinstance(grace, int | float) or not grace > 0:
        raise ManifestError(f"{where}: time_limit_grace must be a positive number of seconds")
    return Solver(_text(table, "id", where), capabilities, float(grace))


def load_component(dir: Path) -> Component:
    path: Path = dir / "component.toml"
    where: str = str(path)
    raw: dict[str, object] = _read(path)
    optional: set[str] = {"needs", "solver", "unlinked_crates"}
    _check_keys(raw, {"name", "version", "licenses", "source"}, optional, where)
    name: str = _text(raw, "name", where, NAME)
    _check(name == dir.name, f"{where}: name {name!r} must equal the directory name {dir.name!r}")
    licenses: tuple[str, ...] = _texts(raw, "licenses", where)
    _check(bool(licenses), f"{where}: licenses must not be empty")

    tables: object = raw["source"]
    if not isinstance(tables, list) or not tables or not all(isinstance(t, dict) for t in tables):
        raise ManifestError(f"{where}: needs at least one [[source]]")
    sources: tuple[Source, ...] = tuple(
        _load_source(table, f"{where}: source") for table in cast(list[dict[str, object]], tables)
    )
    names: list[str] = [source.name for source in sources]
    source_name: str
    for source_name in names:
        _check(names.count(source_name) == 1, f"{where}: source {source_name} is there twice")
    unlinked: tuple[str, ...] = _texts(raw, "unlinked_crates", where)
    _check(
        not unlinked or any(source.cargo_lock for source in sources),
        f"{where}: unlinked_crates needs a source with cargo_lock",
    )

    return Component(
        name=name,
        version=_text(raw, "version", where, VERSION),
        licenses=licenses,
        needs=_texts(raw, "needs", where),
        sources=sources,
        unlinked_crates=unlinked,
        solver=_load_solver(raw["solver"], f"{where}: solver") if "solver" in raw else None,
        dir=dir,
        raw=raw,
    )


def load_components(root: Path) -> dict[str, Component]:
    """Load every root/*/component.toml, and check that `needs` can be satisfied."""
    # load_component checks that a component is named after its directory.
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
    return Toolchain(
        base_image=_image(raw, "base_image", where),
        build_image=_image(raw, "build_image", where),
        platform=_text(raw, "platform", where, NAME),
        cpu_baseline=_text(raw, "cpu_baseline", where),
        allowed_licenses=frozenset(_texts(raw, "allowed_licenses", where)),
    )
