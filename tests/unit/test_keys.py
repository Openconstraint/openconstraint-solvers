import dataclasses
import re

import pytest
from support import write, write_toolchain

from ocs.keys import component_files, component_keys, component_tag
from ocs.manifest import load_components, load_toolchain


@pytest.fixture
def root(tmp_path):
    """cbc, minizinc (needs cbc) and gecode, each with a recipe."""
    write(tmp_path / "components", "cbc")
    write(tmp_path / "components", "minizinc", needs=["cbc"], solver=False)
    write(tmp_path / "components", "gecode", version="6.6.3")
    for path in (tmp_path / "components").iterdir():
        (path / "Containerfile").write_text("FROM scratch\n")
    write_toolchain(tmp_path)
    return tmp_path


@pytest.fixture
def keys(root):
    def current(**toolchain_changes):
        toolchain = load_toolchain(root / "toolchains.toml")
        toolchain = dataclasses.replace(toolchain, **toolchain_changes)
        return component_keys(load_components(root / "components"), toolchain)

    return current


def changed(before, after):
    return {name for name in before if before[name] != after[name]}


def append(path, text):
    path.write_text(path.read_text() + text)


def test_keys_are_sha256_and_differ(keys):
    values = keys().values()
    assert all(re.fullmatch("[0-9a-f]{64}", value) for value in values)
    assert len(set(values)) == 3


def test_keys_do_not_depend_on_where_the_project_is(root, keys, tmp_path_factory):
    before = keys()
    elsewhere = tmp_path_factory.mktemp("elsewhere") / "copy"
    (root / "components").rename(elsewhere)
    toolchain = load_toolchain(root / "toolchains.toml")
    assert component_keys(load_components(elsewhere), toolchain) == before


def test_recipe_change_rebuilds_component_and_dependents_only(root, keys):
    before = keys()
    append(root / "components/cbc/Containerfile", "# x")
    assert changed(before, keys()) == {"cbc", "minizinc"}


def test_leaf_change_rebuilds_only_itself(root, keys):
    before = keys()
    append(root / "components/gecode/Containerfile", "# x")
    assert changed(before, keys()) == {"gecode"}


def test_new_pin_rebuilds_component_and_dependents_only(root, keys):
    before = keys()
    write(root / "components", "cbc", commit="d" * 40)
    assert changed(before, keys()) == {"cbc", "minizinc"}


@pytest.mark.parametrize(
    "change",
    [
        {"build_image": "quay.io/example/build@sha256:" + "3" * 64},
        {"platform": "linux-arm64"},
        {"cpu_baseline": "x86-64-v3"},
    ],
)
def test_toolchain_change_rebuilds_everything(keys, change):
    assert changed(keys(), keys(**change)) == {"cbc", "minizinc", "gecode"}


def test_base_image_change_rebuilds_nothing(keys):
    assert changed(keys(), keys(base_image="quay.io/example/base@sha256:" + "3" * 64)) == set()


def test_capability_change_rebuilds_nothing(root, keys):
    before = keys()
    write(root / "components", "cbc", capabilities=["float_vars"], time_limit_grace=15.0)
    assert changed(before, keys()) == set()


def test_update_rule_change_rebuilds_nothing(root):
    # The loader accepts [update] from Phase 4 on, so put it in by hand.
    toolchain = load_toolchain(root / "toolchains.toml")
    components = load_components(root / "components")
    before = component_keys(components, toolchain)
    components["cbc"].raw["update"] = {"kind": "git-tag"}
    assert changed(before, component_keys(components, toolchain)) == set()


def test_editor_and_hidden_files_are_ignored(root, keys):
    before = keys()
    for name in (".DS_Store", "Containerfile~", ".idea/workspace.xml"):
        path = root / "components/gecode" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("junk")
    assert changed(before, keys()) == set()


def test_new_file_and_its_name_count(root, keys):
    before = keys()
    (root / "components/gecode/a.patch").write_text("x")
    with_a = keys()
    (root / "components/gecode/a.patch").rename(root / "components/gecode/b.patch")
    assert changed(before, with_a) == changed(with_a, keys()) == {"gecode"}


def test_executable_bit_counts(root, keys):
    launcher = root / "components/gecode/launcher"
    launcher.write_text("#!/bin/sh\n")
    launcher.chmod(0o644)
    before = keys()
    launcher.chmod(0o755)
    assert changed(before, keys()) == {"gecode"}


def test_component_files_lists_what_the_build_sees(root):
    gecode = root / "components/gecode"
    (gecode / "patches").mkdir()
    for name in ("patches/one.patch", "Containerfile~", ".hidden"):
        (gecode / name).write_text("x")
    component = load_components(root / "components")["gecode"]
    names = [path.as_posix() for path in component_files(component)]
    assert names == ["Containerfile", "component.toml", "patches/one.patch"]


def test_tag_format(root, keys):
    components = load_components(root / "components")
    toolchain = load_toolchain(root / "toolchains.toml")
    tag = component_tag(components["gecode"], toolchain, keys()["gecode"])
    image = r"ghcr\.io/openconstraint/minizinc-solvers/components/gecode"
    assert re.fullmatch(image + r":6\.6\.3-linux-amd64-[0-9a-f]{16}", tag)
    assert keys()["gecode"].startswith(tag.rpartition("-")[2])
