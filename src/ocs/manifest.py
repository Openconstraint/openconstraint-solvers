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
    valid: bool | str | re.Match[str] | None = (
        isinstance(value, str) and value and (pattern is None or pattern.fullmatch(value))
    )
    _check(bool(valid), f"{where}: {key} is not valid: {value!r}")
    return cast(str, value)


def _texts(table: dict[str, object], key: str, where: str) -> tuple[str, ...]:
    value: object = table.get(key, [])
    valid: bool = isinstance(value, list) and all(isinstance(item, str) and item for item in value)
    _check(valid, f"{where}: {key} must be a list of strings")
    return tuple(cast(list[str], value))


def _load_source(table: dict[str, object], where: str) -> Source:
    required: set[str] = {"name", "repo", "ref", "commit", "url", "sha256"}
    _check_keys(table, required, {"license_files", "license_exception"}, where)
    name: str = _text(table, "name", where, NAME)
    where = f"{where} {name}"
    key: str
    for key in ("repo", "url"):
        value: str = _text(table, key, where)
        _check(value.startswith("https://"), f"{where}: {key} must start with https://")
    license_files: object = table.get("license_files", {})
    _check(isinstance(license_files, dict), f"{where}: license_files must be a table")
    hashes: dict[str, object] = cast(dict[str, object], license_files)
    path: str
    for path in hashes:
        _text(hashes, path, f"{where}: license_files", SHA256)
    exception: str | None = None
    if "license_exception" in table:
        exception = _text(table, "license_exception", where)
        _check(not hashes, f"{where}: license_exception does not go with license_files")
    return Source(
        name=name,
        repo=cast(str, table["repo"]),
        ref=_text(table, "ref", where),
        commit=_text(table, "commit", where, COMMIT),
        url=cast(str, table["url"]),
        sha256=_text(table, "sha256", where, SHA256),
        license_files=cast(dict[str, str], dict(hashes)),
        license_exception=exception,
    )


def _load_solver(table: dict[str, object], where: str) -> Solver:
    _check_keys(table, {"id", "capabilities"}, {"time_limit_grace"}, where)
    capabilities: frozenset[str] = frozenset(_texts(table, "capabilities", where))
    unknown: list[str] = sorted(capabilities - CAPABILITIES)
    _check(not unknown, f"{where}: unknown capability {', '.join(unknown)}")
    grace: object = table.get("time_limit_grace", 5.0)
    valid: bool = isinstance(grace, int | float) and not isinstance(grace, bool) and grace > 0
    _check(valid, f"{where}: time_limit_grace must be a positive number of seconds")
    return Solver(_text(table, "id", where), capabilities, float(cast(float, grace)))


def load_component(dir: Path) -> Component:
    path: Path = dir / "component.toml"
    where: str = str(path)
    raw: dict[str, object] = _read(path)
    _check_keys(raw, {"name", "version", "licenses", "source"}, {"needs", "solver"}, where)
    name: str = _text(raw, "name", where, NAME)
    _check(name == dir.name, f"{where}: name {name!r} must equal the directory name {dir.name!r}")
    licenses: tuple[str, ...] = _texts(raw, "licenses", where)
    _check(bool(licenses), f"{where}: licenses must not be empty")

    tables: object = raw["source"]
    valid: bool | list[object] = (
        isinstance(tables, list) and tables and all(isinstance(t, dict) for t in tables)
    )
    _check(bool(valid), f"{where}: needs at least one [[source]]")
    sources: tuple[Source, ...] = tuple(
        _load_source(table, f"{where}: source") for table in cast(list[dict[str, object]], tables)
    )
    names: list[str] = [source.name for source in sources]
    source_name: str
    for source_name in names:
        _check(names.count(source_name) == 1, f"{where}: source {source_name} is there twice")

    return Component(
        name=name,
        version=_text(raw, "version", where, VERSION),
        licenses=licenses,
        needs=_texts(raw, "needs", where),
        sources=sources,
        solver=_load_solver(cast(dict[str, object], raw["solver"]), f"{where}: solver")
        if "solver" in raw
        else None,
        dir=dir,
        raw=raw,
    )


def load_components(root: Path) -> dict[str, Component]:
    """Load every root/*/component.toml, and check that `needs` can be satisfied."""
    paths: list[Path] = sorted(root.glob("*/component.toml"))
    components: dict[str, Component] = {
        c.name: c for c in (load_component(path.parent) for path in paths)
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


def load_toolchain(path: Path) -> Toolchain:
    where: str = str(path)
    raw: dict[str, object] = _read(path)
    images: set[str] = {"build_image", "base_image"}
    _check_keys(raw, images | {"platform", "cpu_baseline", "allowed_licenses"}, set(), where)
    key: str
    for key in sorted(images):
        image: str = _text(raw, key, where)
        _check(
            bool(IMAGE_WITH_DIGEST.fullmatch(image)),
            f"{where}: {key} needs a digest (name@sha256:...), got {image!r}",
        )
    return Toolchain(
        build_image=cast(str, raw["build_image"]),
        base_image=cast(str, raw["base_image"]),
        platform=_text(raw, "platform", where, NAME),
        cpu_baseline=_text(raw, "cpu_baseline", where),
        allowed_licenses=frozenset(_texts(raw, "allowed_licenses", where)),
    )
