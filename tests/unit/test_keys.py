import dataclasses
import re
from collections.abc import ValuesView
from pathlib import Path
from typing import Protocol

import pytest
from support import Changes, jar_pin, license_text, write, write_java, write_toolchain

from ocs.internal.keys import KEY_FORMAT, component_files, component_keys, component_tag
from ocs.internal.manifest import Component, Toolchain, load_components, load_toolchain


class KeysOf(Protocol):
    """The keys of the project's components, with changes to its toolchain."""

    def __call__(self, **toolchain_changes: str) -> dict[str, str]: ...


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """cbc, minizinc (needs cbc) and gecode, each with a recipe."""
    write(tmp_path / "components", "cbc")
    write(tmp_path / "components", "minizinc", needs=["cbc"], solver=False)
    write(tmp_path / "components", "gecode", version="6.6.3")
    path: Path
    for path in (tmp_path / "components").iterdir():
        (path / "Containerfile").write_text("FROM scratch\n")
    write_toolchain(tmp_path)
    return tmp_path


@pytest.fixture
def keys(root: Path) -> KeysOf:
    def current(**toolchain_changes: str) -> dict[str, str]:
        toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
        toolchain = dataclasses.replace(toolchain, **toolchain_changes)
        return component_keys(load_components(root / "components"), toolchain)

    return current


def changed(before: dict[str, str], after: dict[str, str]) -> set[str]:
    return {name for name in before if before[name] != after[name]}


def append(path: Path, text: str) -> None:
    path.write_text(path.read_text() + text)


def test_keys_are_sha256_and_differ(keys: KeysOf) -> None:
    values: ValuesView[str] = keys().values()
    assert all(re.fullmatch("[0-9a-f]{64}", value) for value in values)
    assert len(set(values)) == 3


def test_keys_do_not_depend_on_where_the_project_is(
    root: Path, keys: KeysOf, tmp_path_factory: pytest.TempPathFactory
) -> None:
    before: dict[str, str] = keys()
    elsewhere: Path = tmp_path_factory.mktemp("elsewhere") / "copy"
    (root / "components").rename(elsewhere)
    toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
    assert component_keys(load_components(elsewhere), toolchain) == before


def test_recipe_change_rebuilds_component_and_dependents_only(root: Path, keys: KeysOf) -> None:
    before: dict[str, str] = keys()
    append(root / "components/cbc/Containerfile", "# x")
    assert changed(before, keys()) == {"cbc", "minizinc"}


def test_leaf_change_rebuilds_only_itself(root: Path, keys: KeysOf) -> None:
    before: dict[str, str] = keys()
    append(root / "components/gecode/Containerfile", "# x")
    assert changed(before, keys()) == {"gecode"}


@pytest.mark.parametrize(
    "change",
    [
        {"version": "2.0"},
        {"licenses": ["EPL-2.0"]},
        {"commit": "d" * 40},
        {"sha256": "e" * 64},
        {"license_files": {"LICENSE": "f" * 64}},
    ],
)
def test_build_input_rebuilds_component_and_dependents_only(
    root: Path, keys: KeysOf, change: Changes
) -> None:
    before: dict[str, str] = keys()
    write(root / "components", "cbc", **change)
    assert changed(before, keys()) == {"cbc", "minizinc"}


@pytest.mark.parametrize(
    "change",
    [
        {"build_image": "quay.io/example/build@sha256:" + "3" * 64},
        {"platform": "linux-arm64"},
        {"cpu_baseline": "x86-64-v3"},
    ],
)
def test_toolchain_change_rebuilds_everything(keys: KeysOf, change: dict[str, str]) -> None:
    assert changed(keys(), keys(**change)) == {"cbc", "minizinc", "gecode"}


def test_base_image_change_rebuilds_nothing(keys: KeysOf) -> None:
    assert changed(keys(), keys(base_image="quay.io/example/base@sha256:" + "3" * 64)) == set()


def test_capability_change_rebuilds_nothing(root: Path, keys: KeysOf) -> None:
    before: dict[str, str] = keys()
    write(root / "components", "cbc", capabilities=["float_vars"], time_limit_grace=15.0)
    assert changed(before, keys()) == set()


def test_explicit_defaults_rebuild_nothing(root: Path, keys: KeysOf) -> None:
    before: dict[str, str] = keys()
    write(root / "components", "cbc", needs=[], build_system="native")
    assert keys() == before


def test_lock_comments_rebuild_nothing(root: Path, keys: KeysOf) -> None:
    before: dict[str, str] = keys()
    append(root / "components/cbc/sources.lock.toml", "# Reason for this pin\n")
    assert keys() == before


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('"Cargo.lock"', '"src/Cargo.lock"'),
        ('["unused"]', '["unused", "other"]'),
        ('"path" = "LICENSE"', '"path" = "COPYING"'),
    ],
)
def test_rust_settings_rebuild_dependents(root: Path, keys: KeysOf, old: str, new: str) -> None:
    directory: Path = write(
        root / "components",
        "cbc",
        build_system="rust",
        rust={
            "cargo_locks": {"demo": "Cargo.lock"},
            "unlinked_crates": ["unused"],
            "license_texts": [license_text()],
        },
    )
    lock: Path = directory / "sources.lock.toml"
    before: dict[str, str] = keys()
    lock.write_text(lock.read_text().replace(old, new))
    assert changed(before, keys()) == {"cbc", "minizinc"}


def test_jar_change_rebuilds_dependents(root: Path, keys: KeysOf) -> None:
    write_java(root / "components", jar_pin(), directory="cbc")
    before: dict[str, str] = keys()
    write_java(root / "components", jar_pin(b"other classes"), directory="cbc")
    assert changed(before, keys()) == {"cbc", "minizinc"}


def test_key_without_jars_stays_as_it_was(keys: KeysOf) -> None:
    # From before there were jars. Another key would build every component again for nothing.
    assert KEY_FORMAT == 4, "a new format changes every key, so update the one below"
    assert keys()["gecode"] == "b323258d8ba3dbd9cdf042fbe2a4fd0bc1c6ee691906def1e404709bc9fda606"


def test_editor_and_hidden_files_are_ignored(root: Path, keys: KeysOf) -> None:
    before: dict[str, str] = keys()
    name: str
    for name in (".DS_Store", "Containerfile~", ".idea/workspace.xml"):
        path: Path = root / "components/gecode" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("junk")
    assert changed(before, keys()) == set()


def test_new_file_and_its_name_count(root: Path, keys: KeysOf) -> None:
    before: dict[str, str] = keys()
    (root / "components/gecode/a.patch").write_text("x")
    with_a: dict[str, str] = keys()
    (root / "components/gecode/a.patch").rename(root / "components/gecode/b.patch")
    assert changed(before, with_a) == changed(with_a, keys()) == {"gecode"}


def test_executable_bit_counts(root: Path, keys: KeysOf) -> None:
    launcher: Path = root / "components/gecode/launcher"
    launcher.write_text("#!/bin/sh\n")
    launcher.chmod(0o644)
    before: dict[str, str] = keys()
    launcher.chmod(0o755)
    assert changed(before, keys()) == {"gecode"}


def test_component_files_lists_what_the_build_sees(root: Path) -> None:
    gecode: Path = root / "components/gecode"
    (gecode / "patches").mkdir()
    name: str
    for name in ("patches/one.patch", "Containerfile~", ".hidden"):
        (gecode / name).write_text("x")
    component: Component = load_components(root / "components")["gecode"]
    names: list[str] = [path.as_posix() for path in component_files(component)]
    assert names == ["Containerfile", "patches/one.patch"]


def test_tag_format(root: Path, keys: KeysOf) -> None:
    components: dict[str, Component] = load_components(root / "components")
    toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
    tag: str = component_tag(components["gecode"], toolchain, keys()["gecode"])
    image: str = r"ghcr\.io/openconstraint/minizinc-solvers/components/gecode"
    assert re.fullmatch(image + r":6\.6\.3-linux-amd64-[0-9a-f]{16}", tag)
    assert keys()["gecode"].startswith(tag.rpartition("-")[2])


def test_key_format_bump_rebuilds_everything(keys: KeysOf, monkeypatch: pytest.MonkeyPatch) -> None:
    before: dict[str, str] = keys()
    monkeypatch.setattr("ocs.internal.keys.KEY_FORMAT", KEY_FORMAT + 1)
    assert changed(before, keys()) == {"cbc", "minizinc", "gecode"}
