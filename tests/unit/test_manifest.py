from pathlib import Path

import pytest
from support import Changes, write, write_toolchain

from ocs.manifest import (
    Component,
    ManifestError,
    Toolchain,
    build_order,
    load_component,
    load_components,
    load_toolchain,
)

ROOT: Path = Path(__file__).parents[2]


def test_loads_valid_component(tmp_path: Path) -> None:
    c: Component = load_component(write(tmp_path))
    assert c.solver is not None
    assert (c.name, c.sources[0].commit, c.solver.time_limit_grace) == ("demo", "a" * 40, 5.0)


def test_loads_component_without_solver(tmp_path: Path) -> None:
    assert load_component(write(tmp_path, solver=False)).solver is None


def test_lock_file_and_unlinked_crates_are_optional(tmp_path: Path) -> None:
    c: Component = load_component(write(tmp_path))
    assert (c.sources[0].cargo_lock, c.unlinked_crates) == (None, ())
    path: Path = write(tmp_path, "rust", cargo_lock="Cargo.lock", unlinked_crates=["r-efi"])
    c = load_component(path)
    assert (c.sources[0].cargo_lock, c.unlinked_crates) == ("Cargo.lock", ("r-efi",))


@pytest.mark.parametrize(
    "change, message",
    [
        ({"commit": "abc123"}, "commit"),  # not 40 hex characters
        ({"sha256": "xyz"}, "sha256"),
        ({"license_files": {"LICENSE": "xyz"}}, "LICENSE"),
        ({"url": "http://example.org/a.tar.gz"}, "https"),
        ({"licenses": []}, "licenses"),
        ({"licenses": "MIT"}, "licenses"),  # a string would be read as the letters M, I, T
        ({"capabilities": ["flies"]}, "flies"),
        ({"time_limit_grace": -1}, "time_limit_grace"),
        ({"time_limit_grace": True}, "time_limit_grace"),  # a bool is an int in Python
        ({"extra_key": 1}, "extra_key"),  # typos must not pass silently
        ({"name": "other"}, "directory"),  # name must equal the directory name
        ({"version": "1.2 beta"}, "version"),  # becomes part of an image tag
        ({"cargo_lock": ""}, "cargo_lock is not valid"),
        ({"cargo_lock": 1}, "cargo_lock is not valid"),
        # A string would be read as letters here too.
        ({"unlinked_crates": "r-efi"}, "unlinked_crates must be a list"),
        ({"unlinked_crates": ["r-efi"]}, "unlinked_crates.*cargo_lock"),
    ],
)
def test_rejects_bad_component(tmp_path: Path, change: Changes, message: str) -> None:
    with pytest.raises(ManifestError, match=message):
        load_component(write(tmp_path, **change))


def test_grace_must_not_be_nan(tmp_path: Path) -> None:
    # TOML has nan, which is neither above zero nor at most zero.
    path: Path = write(tmp_path, time_limit_grace=1) / "component.toml"
    path.write_text(path.read_text().replace("time_limit_grace = 1", "time_limit_grace = nan"))
    with pytest.raises(ManifestError, match="time_limit_grace must be"):
        load_component(path.parent)


@pytest.mark.parametrize("value", ["false", '"org.example.demo"', "[]"])
def test_solver_must_be_a_table(tmp_path: Path, value: str) -> None:
    path: Path = write(tmp_path, solver=False) / "component.toml"
    path.write_text(f"solver = {value}\n" + path.read_text())  # above the first table
    with pytest.raises(ManifestError, match="solver must be a table"):
        load_component(path.parent)


@pytest.mark.parametrize("key", ["name", "version", "licenses", "commit", "sha256", "url", "id"])
def test_missing_key_is_named(tmp_path: Path, key: str) -> None:
    path: Path = write(tmp_path) / "component.toml"
    lines: list[str] = path.read_text().splitlines()
    position: int = next(i for i, line in enumerate(lines) if line.startswith(f"{key} = "))
    del lines[position]
    path.write_text("\n".join(lines))
    with pytest.raises(ManifestError, match=f"missing.*{key}"):
        load_component(path.parent)


def test_exception_next_to_licence_files_is_refused(tmp_path: Path) -> None:
    # Once there is a licence, the exception must go.
    with pytest.raises(ManifestError, match="demo: license_exception.*license_files"):
        load_component(write(tmp_path, license_exception="nobody answered"))


@pytest.mark.parametrize("reason", ["", True])
def test_empty_exception_is_refused(tmp_path: Path, reason: str | bool) -> None:
    with pytest.raises(ManifestError, match="demo: license_exception is not valid"):
        load_component(write(tmp_path, license_files={}, license_exception=reason))


def test_component_needs_a_source(tmp_path: Path) -> None:
    path: Path = write(tmp_path, solver=False) / "component.toml"
    path.write_text(path.read_text().split("[[source]]")[0])
    with pytest.raises(ManifestError, match="source"):
        load_component(path.parent)


def test_source_names_must_differ(tmp_path: Path) -> None:
    path: Path = write(tmp_path, solver=False) / "component.toml"
    path.write_text(path.read_text() + "\n[[source]]" + path.read_text().split("[[source]]")[1])
    with pytest.raises(ManifestError, match="demo.*twice"):
        load_component(path.parent)


def test_loads_valid_toolchain(tmp_path: Path) -> None:
    toolchain: Toolchain = load_toolchain(write_toolchain(tmp_path))
    assert toolchain.platform == "linux-amd64"
    assert toolchain.allowed_licenses == {"MIT", "EPL-2.0"}


@pytest.mark.parametrize("key", ["build_image", "base_image"])
def test_toolchain_images_need_digests(tmp_path: Path, key: str) -> None:
    with pytest.raises(ManifestError, match=f"{key}.*digest"):
        load_toolchain(write_toolchain(tmp_path, **{key: "debian:13-slim"}))


def test_unknown_need_is_rejected(tmp_path: Path) -> None:
    write(tmp_path, needs=["ghost"])
    with pytest.raises(ManifestError, match="ghost"):
        load_components(tmp_path)


def test_build_order_puts_needs_first(tmp_path: Path) -> None:
    write(tmp_path, "minizinc", needs=["cbc"])
    write(tmp_path, "cbc")
    write(tmp_path, "gecode")
    components: dict[str, Component] = load_components(tmp_path)
    assert build_order(components, ["minizinc"]) == ["cbc", "minizinc"]


def test_build_order_rejects_unknown_name(tmp_path: Path) -> None:
    with pytest.raises(ManifestError, match="gecoed"):
        build_order(load_components(tmp_path), ["gecoed"])


def test_cycle_is_rejected(tmp_path: Path) -> None:
    write(tmp_path, "a", needs=["b"])
    write(tmp_path, "b", needs=["a"])
    with pytest.raises(ManifestError, match="cycle"):
        load_components(tmp_path)


def test_repository_manifests_load() -> None:
    load_toolchain(ROOT / "toolchains.toml")
    load_components(ROOT / "components")
