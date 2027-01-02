from pathlib import Path

import pytest
from support import Changes, jar_pin, license_text, write, write_java, write_toolchain

from ocs.internal.manifest import (
    Component,
    Jar,
    LicenseText,
    ManifestError,
    Source,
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


def test_directory_names_the_component_but_not_its_source(tmp_path: Path) -> None:
    component: Component = load_component(write(tmp_path, "solver-cp"))
    assert component.name == "solver-cp"
    assert component.sources[0].name == "demo"
    assert component.needs == ()
    assert component.build_system == "native"
    assert component.cargo_locks == {}
    assert component.unlinked_crates == ()


def test_invalid_directory_name_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ManifestError, match="directory name"):
        load_component(write(tmp_path, "Bad Name"))


def test_requires_source_lock(tmp_path: Path) -> None:
    directory: Path = write(tmp_path)
    (directory / "sources.lock.toml").unlink()
    with pytest.raises(ManifestError, match="sources.lock.toml"):
        load_component(directory)


@pytest.mark.parametrize(
    "field", ['cargo_lock = "Cargo.lock"', 'license_exception = "no licence"', "[unexpected]"]
)
def test_rejects_unknown_lock_fields(tmp_path: Path, field: str) -> None:
    path: Path = write(tmp_path) / "sources.lock.toml"
    path.write_text(path.read_text() + field + "\n")
    with pytest.raises(ManifestError, match="sources.lock.toml.*unknown key"):
        load_component(path.parent)


def test_rust_locks_use_source_names(tmp_path: Path) -> None:
    path: Path = write(
        tmp_path, "solver", build_system="rust", rust={"cargo_locks": {"demo": "src/Cargo.lock"}}
    )
    component: Component = load_component(path)
    assert component.cargo_locks == {"demo": "src/Cargo.lock"}
    assert component.unlinked_crates == ()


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
        ({"build_system": "other"}, "build_system"),
        ({"version": "1.2 beta"}, "version"),  # becomes part of an image tag
        ({"rust": {"cargo_locks": {"demo": "Cargo.lock"}}}, "unknown key rust"),
        ({"build_system": "rust"}, "missing rust"),
        ({"java": {"jars": [jar_pin()]}}, "unknown key java"),
        ({"build_system": "java"}, "missing java"),
    ],
)
def test_rejects_bad_component(tmp_path: Path, change: Changes, message: str) -> None:
    with pytest.raises(ManifestError, match=message):
        load_component(write(tmp_path, **change))


@pytest.mark.parametrize(
    "rust, message",
    [
        (False, "rust must be a table"),
        ({}, "missing cargo_locks"),
        ({"cargo_locks": {}, "typo": 1}, "unknown key typo"),
        ({"cargo_locks": {}}, "non-empty table"),
        ({"cargo_locks": ["demo"]}, "non-empty table"),
        ({"cargo_locks": {"missing": "Cargo.lock"}}, "unknown source 'missing'"),
        ({"cargo_locks": {"demo": ""}}, "demo is not valid"),
        ({"cargo_locks": {"demo": 1}}, "demo is not valid"),
        ({"cargo_locks": {"demo": "../Cargo.lock"}}, "invalid Cargo lock path"),
        ({"cargo_locks": {"demo": "/Cargo.lock"}}, "invalid Cargo lock path"),
        ({"cargo_locks": {"demo": "Cargo.lock"}, "unlinked_crates": "a"}, "must be a list"),
    ],
)
def test_rejects_invalid_rust_metadata(tmp_path: Path, rust: object, message: str) -> None:
    with pytest.raises(ManifestError, match=message):
        load_component(write(tmp_path, build_system="rust", rust=rust))


def _write_texts(root: Path, *texts: dict[str, str]) -> Path:
    rust: dict[str, object] = {"cargo_locks": {"demo": "Cargo.lock"}, "license_texts": list(texts)}
    return write(root, build_system="rust", rust=rust)


def test_loads_licence_texts(tmp_path: Path) -> None:
    other: dict[str, str] = license_text(version="2.0.0", reason="It moved.")
    texts: tuple[LicenseText, ...] = load_component(
        _write_texts(tmp_path, license_text(), other)
    ).license_texts
    assert [(text.directory, text.reason) for text in texts] == [
        ("alpha-1.0.0", None),
        ("alpha-2.0.0", "It moved."),
    ]


@pytest.mark.parametrize(
    "change, message",
    [
        ({"commit": "main"}, "commit is not valid"),
        ({"sha256": "abc"}, "sha256 is not valid"),
        ({"repo": "https://example.org/alpha"}, "repo is not valid"),
        ({"path": "../LICENSE"}, "invalid path"),
        ({"path": "LICENSE?raw"}, "path is not valid"),
        ({"reason": " "}, "reason is not valid"),
        ({"typo": "x"}, "unknown key typo"),
    ],
)
def test_rejects_invalid_licence_text(tmp_path: Path, change: dict[str, str], message: str) -> None:
    with pytest.raises(ManifestError, match=message):
        load_component(_write_texts(tmp_path, license_text() | change))


def test_rejects_two_texts_for_one_crate(tmp_path: Path) -> None:
    with pytest.raises(ManifestError, match="alpha-1.0.0 is there twice"):
        load_component(_write_texts(tmp_path, license_text(), license_text(path="COPYING")))


def test_loads_jars(tmp_path: Path) -> None:
    tool: dict[str, object] = jar_pin(
        artifact="tool",
        version="1.13-1",
        classifier="complete",
        build_only=True,
        repo="https://bitbucket.org/example/tool",
        reason="The release has no commit.",
    )
    component: Component = load_component(write_java(tmp_path, jar_pin(), tool))
    assert component.build_system == "java"
    first: Jar
    second: Jar
    first, second = component.jars
    assert (first.file_name, second.file_name) == ("alpha-1.0.0.jar", "tool-1.13-1-complete.jar")
    assert (first.classifier, first.build_only, first.reason) == (None, False, None)
    assert (second.build_only, second.reason) == (True, "The release has no commit.")


@pytest.mark.parametrize(
    "change, message",
    [
        ({"group": "org/example"}, "group is not valid"),
        ({"artifact": "../alpha"}, "artifact is not valid"),
        ({"version": "1/0"}, "version is not valid"),
        ({"classifier": ""}, "classifier is not valid"),
        ({"sha256": "abc"}, "sha256 is not valid"),
        ({"license": " "}, "license is not valid"),
        ({"commit": "main"}, "commit is not valid"),
        ({"repo": "https://example.org/a/alpha"}, "repo is not valid"),  # an unknown host
        ({"repo": "https://github.com/alpha"}, "repo is not valid"),
        ({"license_files": {}}, "license_files must be a non-empty table"),
        ({"license_files": {"../LICENSE": "c" * 64}}, "invalid path"),
        ({"license_files": {"LICENSE?raw": "c" * 64}}, "invalid path"),
        ({"license_files": {"LICENSE": "abc"}}, "LICENSE is not valid"),
        ({"build_only": "yes"}, "build_only must be true or false"),
        ({"reason": " "}, "reason is not valid"),
        ({"typo": "x"}, "unknown key typo"),
    ],
)
def test_rejects_invalid_jar(tmp_path: Path, change: dict[str, object], message: str) -> None:
    with pytest.raises(ManifestError, match=message):
        load_component(write_java(tmp_path, jar_pin() | change))


def test_rejects_the_same_jar_twice(tmp_path: Path) -> None:
    # Both would be vendor/alpha-1.0.0.jar.
    with pytest.raises(ManifestError, match="alpha-1.0.0.jar is there twice"):
        load_component(write_java(tmp_path, jar_pin(), jar_pin(group="org.other")))


@pytest.mark.parametrize("java", [False, {}, {"jars": []}, {"jars": "a"}, {"jars": ["a"]}])
def test_rejects_invalid_java_metadata(tmp_path: Path, java: object) -> None:
    with pytest.raises(ManifestError, match="java"):
        load_component(write(tmp_path, build_system="java", java=java))


@pytest.mark.parametrize("value, seconds", [("1", 1.0), ("2.5", 2.5)])
def test_grace_may_be_an_integer_or_a_float(tmp_path: Path, value: str, seconds: float) -> None:
    component: Component = load_component(_write_grace(tmp_path, value))
    assert component.solver is not None
    assert component.solver.time_limit_grace == seconds


# TOML has nan, which is neither above zero nor at most zero. A float that is too large becomes
# inf, and an integer that is too large cannot become a float.
@pytest.mark.parametrize(
    "value", ["0", "0.0", "nan", "inf", "-inf", "1e999", pytest.param("1" + "0" * 400, id="10^400")]
)
def test_grace_must_be_finite_and_positive(tmp_path: Path, value: str) -> None:
    with pytest.raises(ManifestError, match="time_limit_grace must be a finite, positive number"):
        load_component(_write_grace(tmp_path, value))


def _write_grace(root: Path, value: str) -> Path:
    """Write a component with this TOML text as its time_limit_grace."""
    path: Path = write(root, time_limit_grace=1) / "component.toml"
    path.write_text(path.read_text().replace("time_limit_grace = 1", f"time_limit_grace = {value}"))
    return path.parent


@pytest.mark.parametrize("value", ["false", '"org.example.demo"', "[]"])
def test_solver_must_be_a_table(tmp_path: Path, value: str) -> None:
    path: Path = write(tmp_path, solver=False) / "component.toml"
    path.write_text(f"solver = {value}\n" + path.read_text())  # above the first table
    with pytest.raises(ManifestError, match="solver must be a table"):
        load_component(path.parent)


@pytest.mark.parametrize(
    "key", ["name", "version", "licenses", "commit", "sha256", "url", "id", "license_files"]
)
def test_missing_key_is_named(tmp_path: Path, key: str) -> None:
    filename: str = (
        "component.toml" if key in {"version", "licenses", "id"} else "sources.lock.toml"
    )
    path: Path = write(tmp_path) / filename
    lines: list[str] = path.read_text().splitlines()
    position: int = next(i for i, line in enumerate(lines) if line.startswith(f"{key} = "))
    del lines[position]
    path.write_text("\n".join(lines))
    with pytest.raises(ManifestError, match=f"missing.*{key}"):
        load_component(path.parent)


def test_rejects_empty_licence_table(tmp_path: Path) -> None:
    with pytest.raises(ManifestError, match="demo: license_files must be a non-empty table"):
        load_component(write(tmp_path, license_files={}))


def test_component_needs_a_source(tmp_path: Path) -> None:
    path: Path = write(tmp_path) / "sources.lock.toml"
    path.write_text("source = []\n")
    with pytest.raises(ManifestError, match="at least one"):
        load_component(path.parent)


def test_source_names_must_differ(tmp_path: Path) -> None:
    path: Path = write(tmp_path) / "sources.lock.toml"
    path.write_text(path.read_text() * 2)
    with pytest.raises(ManifestError, match="demo.*twice"):
        load_component(path.parent)


def test_loads_valid_toolchain(tmp_path: Path) -> None:
    toolchain: Toolchain = load_toolchain(write_toolchain(tmp_path))
    assert toolchain.platform == "linux-amd64"
    assert toolchain.allowed_licenses == {"MIT", "EPL-2.0"}


def test_unsupported_platform_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ManifestError, match="'linux-arm64' is not supported.*linux-amd64"):
        load_toolchain(write_toolchain(tmp_path, platform="linux-arm64"))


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
    components: dict[str, Component] = load_components(ROOT / "components")
    pumpkin: Component = components["pumpkin"]
    assert pumpkin.build_system == "rust"
    assert pumpkin.cargo_locks == {"pumpkin": "Cargo.lock"}
    assert pumpkin.unlinked_crates == ("defmt-parser", "difflib", "r-efi")
    assert components["picat-cp"].sources[0].name == "picat37"


def test_rust_solvers_use_the_same_rust() -> None:
    pins: list[Source] = [
        source
        for component in load_components(ROOT / "components").values()
        for source in component.sources
        if source.name == "rust"
    ]
    assert len(pins) >= 2
    assert all(pin == pins[0] for pin in pins)
