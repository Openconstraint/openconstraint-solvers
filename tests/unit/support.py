"""Helpers that write small, valid projects for the unit tests."""

import json
from pathlib import Path

SOLVER_KEYS = {"id", "capabilities", "time_limit_grace"}
SOURCE_KEYS = {"repo", "ref", "commit", "url", "sha256", "license_files"}


def _toml(value) -> str:
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)} = {_toml(v)}" for k, v in value.items()) + "}"
    return json.dumps(value)


def _lines(table: dict) -> str:
    return "".join(f"{key} = {_toml(value)}\n" for key, value in table.items())


def write(root: Path, directory: str = "demo", *, solver: bool = True, **changes) -> Path:
    """Write a valid component with one source to root/directory, then apply the changes."""
    top = {"name": directory, "version": "1.2.3", "licenses": ["MIT"], "needs": []}
    source = {
        "name": "demo",
        "repo": "https://example.org/demo",
        "ref": "v1.2.3",
        "commit": "a" * 40,
        "url": "https://example.org/demo.tar.gz",
        "sha256": "b" * 64,
        "license_files": {"LICENSE": "c" * 64},
    }
    table = {"id": "org.example.demo", "capabilities": ["all_solutions"]}
    for key, value in changes.items():
        if key in SOURCE_KEYS:
            source[key] = value
        elif key in SOLVER_KEYS:
            table[key] = value
        else:
            top[key] = value
    text = _lines(top) + "\n[[source]]\n" + _lines(source)
    if solver:
        text += "\n[solver]\n" + _lines(table)
    path = root / directory
    path.mkdir(parents=True, exist_ok=True)
    (path / "component.toml").write_text(text)
    return path


def write_toolchain(root: Path, **changes) -> Path:
    table = {
        "build_image": "quay.io/example/build@sha256:" + "1" * 64,
        "base_image": "quay.io/example/base@sha256:" + "2" * 64,
        "platform": "linux-amd64",
        "cpu_baseline": "x86-64",
        "allowed_licenses": ["MIT", "EPL-2.0"],
    }
    path = root / "toolchains.toml"
    path.write_text(_lines(table | changes))
    return path
