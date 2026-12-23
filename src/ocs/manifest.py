"""Loads and validates component manifests and the toolchain file."""

import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

CAPABILITIES = frozenset(
    {"all_solutions", "num_solutions", "intermediate_solutions", "float_vars", "set_vars"}
)

COMMIT = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
IMAGE_WITH_DIGEST = re.compile(r"[^\s@]+@sha256:[0-9a-f]{64}")
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # used in paths and image names
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._]*")  # used in image tags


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
    raw: dict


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


def _read(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ManifestError(f"{path}: {error}") from error


def _check_keys(table: dict, required: set[str], optional: set[str], where: str) -> None:
    missing = sorted(required - table.keys())
    unknown = sorted(table.keys() - required - optional)
    _check(not missing, f"{where}: missing {', '.join(missing)}")
    _check(not unknown, f"{where}: unknown key {', '.join(unknown)}")


def _text(table: dict, key: str, where: str, pattern: re.Pattern | None = None) -> str:
    value = table[key]
    valid = isinstance(value, str) and value and (pattern is None or pattern.fullmatch(value))
    _check(bool(valid), f"{where}: {key} is not valid: {value!r}")
    return value


def _texts(table: dict, key: str, where: str) -> tuple[str, ...]:
    value = table.get(key, [])
    valid = isinstance(value, list) and all(isinstance(item, str) and item for item in value)
    _check(valid, f"{where}: {key} must be a list of strings")
    return tuple(value)


def _load_source(table: dict, where: str) -> Source:
    required = {"name", "repo", "ref", "commit", "url", "sha256"}
    _check_keys(table, required, {"license_files", "license_exception"}, where)
    name = _text(table, "name", where, NAME)
    where = f"{where} {name}"
    for key in ("repo", "url"):
        value = _text(table, key, where)
        _check(value.startswith("https://"), f"{where}: {key} must start with https://")
    license_files = table.get("license_files", {})
    _check(isinstance(license_files, dict), f"{where}: license_files must be a table")
    for path in license_files:
        _text(license_files, path, f"{where}: license_files", SHA256)
    exception = None
    if "license_exception" in table:
        exception = _text(table, "license_exception", where)
        _check(not license_files, f"{where}: license_exception does not go with license_files")
    return Source(
        name=name,
        repo=table["repo"],
        ref=_text(table, "ref", where),
        commit=_text(table, "commit", where, COMMIT),
        url=table["url"],
        sha256=_text(table, "sha256", where, SHA256),
        license_files=dict(license_files),
        license_exception=exception,
    )


def _load_solver(table: dict, where: str) -> Solver:
    _check_keys(table, {"id", "capabilities"}, {"time_limit_grace"}, where)
    capabilities = frozenset(_texts(table, "capabilities", where))
    unknown = sorted(capabilities - CAPABILITIES)
    _check(not unknown, f"{where}: unknown capability {', '.join(unknown)}")
    grace = table.get("time_limit_grace", 5.0)
    valid = isinstance(grace, int | float) and not isinstance(grace, bool) and grace > 0
    _check(valid, f"{where}: time_limit_grace must be a positive number of seconds")
    return Solver(_text(table, "id", where), capabilities, float(grace))


def load_component(dir: Path) -> Component:
    path = dir / "component.toml"
    where = str(path)
    raw = _read(path)
    _check_keys(raw, {"name", "version", "licenses", "source"}, {"needs", "solver"}, where)
    name = _text(raw, "name", where, NAME)
    _check(name == dir.name, f"{where}: name {name!r} must equal the directory name {dir.name!r}")
    licenses = _texts(raw, "licenses", where)
    _check(bool(licenses), f"{where}: licenses must not be empty")

    tables = raw["source"]
    valid = isinstance(tables, list) and tables and all(isinstance(t, dict) for t in tables)
    _check(bool(valid), f"{where}: needs at least one [[source]]")
    sources = tuple(_load_source(table, f"{where}: source") for table in tables)
    names = [source.name for source in sources]
    for source_name in names:
        _check(names.count(source_name) == 1, f"{where}: source {source_name} is there twice")

    return Component(
        name=name,
        version=_text(raw, "version", where, VERSION),
        licenses=licenses,
        needs=_texts(raw, "needs", where),
        sources=sources,
        solver=_load_solver(raw["solver"], f"{where}: solver") if "solver" in raw else None,
        dir=dir,
        raw=raw,
    )


def load_components(root: Path) -> dict[str, Component]:
    """Load every root/*/component.toml, and check that `needs` can be satisfied."""
    paths = sorted(root.glob("*/component.toml"))
    components = {c.name: c for c in (load_component(path.parent) for path in paths)}
    build_order(components, components)
    return components


def build_order(components: dict[str, Component], names: Iterable[str]) -> list[str]:
    """Return the names and everything they need, needs first."""
    graph: dict[str, tuple[str, ...]] = {}
    waiting = sorted(names)
    while waiting:
        name = waiting.pop()
        if name in graph:
            continue
        _check(name in components, f"unknown component {name!r}")
        graph[name] = components[name].needs
        for need in graph[name]:
            _check(need in components, f"{name}: needs unknown component {need!r}")
        waiting.extend(graph[name])
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as error:
        raise ManifestError(f"components need each other in a cycle: {error.args[1]}") from error


def load_toolchain(path: Path) -> Toolchain:
    where = str(path)
    raw = _read(path)
    images = {"build_image", "base_image"}
    _check_keys(raw, images | {"platform", "cpu_baseline", "allowed_licenses"}, set(), where)
    for key in sorted(images):
        image = _text(raw, key, where)
        _check(
            bool(IMAGE_WITH_DIGEST.fullmatch(image)),
            f"{where}: {key} needs a digest (name@sha256:...), got {image!r}",
        )
    return Toolchain(
        build_image=raw["build_image"],
        base_image=raw["base_image"],
        platform=_text(raw, "platform", where, NAME),
        cpu_baseline=_text(raw, "cpu_baseline", where),
        allowed_licenses=frozenset(_texts(raw, "allowed_licenses", where)),
    )
