"""The crates of a Cargo.lock: what is downloaded, vendored, checked and written as notices."""

import json
from pathlib import Path

import pytest
from support import (
    LICENSE,
    REGISTRY,
    Server,
    files_in,
    make_crate,
    make_tar,
    sha256,
    write,
    write_rust,
    write_toolchain,
)

from ocs.cli import main
from ocs.crates import allows, crate_problems, locked_crates, vendor, write_crate_licenses
from ocs.manifest import Component, Toolchain, load_component, load_toolchain
from ocs.sources import SourceError

ALLOWED: set[str] = {"MIT", "Apache-2.0", "MPL-2.0", "Zlib", "Unicode-3.0"}


def component(
    tmp_path: Path,
    cache: Path,
    crates: dict[str, bytes],
    *,
    extra_lock: str = "",
    unlinked_crates: tuple[str, ...] = (),
) -> Component:
    path: Path = write_rust(
        tmp_path / "components",
        cache,
        crates,
        extra_lock=extra_lock,
        unlinked_crates=unlinked_crates,
    )
    return load_component(path)


def problems_of(tmp_path: Path, cache: Path, loaded: Component) -> list[str]:
    path: Path = write_toolchain(tmp_path, allowed_licenses=sorted(ALLOWED))
    toolchain: Toolchain = load_toolchain(path)
    return crate_problems(loaded, toolchain, cache)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("MIT OR Apache-2.0", True),
        ("MIT/Apache-2.0", True),  # the old spelling of OR
        ("Unlicense OR MIT", True),
        ("Apache-2.0 WITH LLVM-exception", True),  # an exception only adds permissions
        ("(MIT OR Apache-2.0) AND Unicode-3.0", True),
        ("MIT OR Apache-2.0 AND GPL-3.0-only", True),  # AND binds more than OR
        ("(MIT OR Apache-2.0) AND GPL-3.0-only", False),
        ("MIT AND GPL-3.0-only", False),
        ("LGPL-2.1-or-later", False),
        ("", False),
        ("MIT OR", False),
        ("(MIT", False),
        ("MIT Apache-2.0", False),
    ],
)
def test_allows(expression: str, expected: bool) -> None:
    assert allows(expression, ALLOWED) is expected


def test_locked_crates_are_those_from_the_registry(tmp_path: Path, cache: Path) -> None:
    crates: dict[str, bytes] = {"beta": make_crate("beta"), "alpha": make_crate("alpha")}
    loaded: Component = component(tmp_path, cache, crates)
    assert [c.directory for c in locked_crates(loaded, cache)] == ["alpha-1.0.0", "beta-1.0.0"]


def test_component_without_a_lock_file_has_no_crates(tmp_path: Path, cache: Path) -> None:
    loaded: Component = load_component(write(tmp_path))
    assert locked_crates(loaded, cache) == []
    write_crate_licenses(loaded, cache, tmp_path / "licenses")
    assert not (tmp_path / "licenses").exists()


def test_vendor_writes_what_cargo_expects(tmp_path: Path, cache: Path) -> None:
    data: bytes = make_crate("alpha")
    vendor(component(tmp_path, cache, {"alpha": data}), cache, tmp_path / "vendor")
    directory: Path = tmp_path / "vendor" / "alpha-1.0.0"
    assert (directory / "src/lib.rs").is_file()
    written: str = (directory / ".cargo-checksum.json").read_text()
    assert json.loads(written) == {"files": {}, "package": sha256(data)}


def test_crates_are_downloaded(
    tmp_path: Path, cache: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    data: bytes = make_crate("alpha")
    loaded: Component = component(tmp_path, cache, {"alpha": data})
    (cache / sha256(data)).unlink()
    url: str = server.url + "/{name}/{name}-{version}.crate"
    monkeypatch.setattr("ocs.crates.URL", url)
    server.files["/alpha/alpha-1.0.0.crate"] = data
    vendor(loaded, cache, tmp_path / "vendor")
    assert server.requests == ["/alpha/alpha-1.0.0.crate"]


def test_wrong_checksum_is_refused(
    tmp_path: Path, cache: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    data: bytes = make_crate("alpha")
    loaded: Component = component(tmp_path, cache, {"alpha": data})
    (cache / sha256(data)).unlink()
    monkeypatch.setattr("ocs.crates.URL", server.url + "/{name}-{version}.crate")
    server.files["/alpha-1.0.0.crate"] = make_crate("alpha", license="Apache-2.0")
    with pytest.raises(SourceError, match=f"expected {sha256(data)}"):
        vendor(loaded, cache, tmp_path / "vendor")


def test_a_crate_cannot_write_into_another_directory(tmp_path: Path, cache: Path) -> None:
    data: bytes = make_tar("beta-1.0.0", {"src/lib.rs": b""})  # listed as alpha
    loaded: Component = component(tmp_path, cache, {"alpha": data})
    with pytest.raises(SourceError, match="alpha-1.0.0"):
        vendor(loaded, cache, tmp_path / "vendor")


@pytest.mark.parametrize(("commit", "pinned"), [("a" * 40, True), ("f" * 40, False)])
def test_git_dependency_needs_a_pinned_source(
    tmp_path: Path, cache: Path, commit: str, pinned: bool
) -> None:
    # The one source of the component has the commit of 40 times "a".
    extra: str = '\n[[package]]\nname = "fnv"\nversion = "1.0.7"\n'
    extra += f'source = "git+https://example.org/fnv?branch=main#{commit}"\n'
    loaded: Component = component(tmp_path, cache, {}, extra_lock=extra)
    if pinned:
        assert locked_crates(loaded, cache) == []
    else:
        with pytest.raises(SourceError, match="fnv.*no \\[\\[source\\]\\]"):
            locked_crates(loaded, cache)


def test_unknown_registry_is_refused(tmp_path: Path, cache: Path) -> None:
    extra: str = '\n[[package]]\nname = "odd"\nversion = "1.0.0"\n'
    extra += 'source = "registry+https://example.org/index"\n'
    loaded: Component = component(tmp_path, cache, {}, extra_lock=extra)
    with pytest.raises(SourceError, match="odd.*example.org"):
        locked_crates(loaded, cache)


def test_lock_file_must_be_in_the_archive(tmp_path: Path, cache: Path) -> None:
    path: Path = write_rust(tmp_path / "components", cache, {}) / "component.toml"
    path.write_text(path.read_text().replace('"Cargo.lock"', '"rust/Cargo.lock"'))
    with pytest.raises(SourceError, match="rust/Cargo.lock is not in the archive"):
        locked_crates(load_component(path.parent), cache)


@pytest.mark.parametrize(
    ("license", "message"),
    [("GPL-3.0-only", "GPL-3.0-only"), (None, "no licence expression")],
)
def test_forbidden_licence_is_a_problem(
    tmp_path: Path, cache: Path, license: str | None, message: str
) -> None:
    crates: dict[str, bytes] = {"alpha": make_crate("alpha", license=license)}
    loaded: Component = component(tmp_path, cache, crates)
    problem: str
    (problem,) = problems_of(tmp_path, cache, loaded)
    assert "demo: crate alpha-1.0.0" in problem and message in problem


@pytest.mark.parametrize(
    "files",
    [
        {},
        # Notices of code that the crate contains say nothing about the crate itself.
        {"vendor/c/LICENSE": LICENSE},
        # Source files about licences are no licence texts.
        {"src/LicenseProtection/mod.rs": b"", "src/license.rs": b"", "license.rs": b""},
        # A notice or a line of copyright gives no licence.
        {"NOTICE": b"Thanks.\n"},
        {"COPYRIGHT": b"Copyright the authors.\n"},
    ],
    ids=["none", "nested", "source", "notice", "copyright"],
)
def test_missing_licence_text_is_a_problem(
    tmp_path: Path, cache: Path, files: dict[str, bytes]
) -> None:
    loaded: Component = component(tmp_path, cache, {"alpha": make_crate("alpha", files=files)})
    assert problems_of(tmp_path, cache, loaded) == ["demo: crate alpha-1.0.0 has no licence text"]


@pytest.mark.parametrize(
    "name", ["LICENSE-MIT", "license.txt", "COPYING", "UNLICENSE", "LICENSES/MIT.txt"]
)
def test_licence_text_is_found(tmp_path: Path, cache: Path, name: str) -> None:
    crates: dict[str, bytes] = {"alpha": make_crate("alpha", files={name: LICENSE})}
    loaded: Component = component(tmp_path, cache, crates)
    assert problems_of(tmp_path, cache, loaded) == []


def test_unlinked_crate_needs_no_licence_text(tmp_path: Path, cache: Path) -> None:
    crates: dict[str, bytes] = {"alpha": make_crate("alpha", files={})}
    loaded: Component = component(tmp_path, cache, crates, unlinked_crates=("alpha",))
    assert problems_of(tmp_path, cache, loaded) == []


def test_unlinked_crate_must_be_in_the_lock_file(tmp_path: Path, cache: Path) -> None:
    loaded: Component = component(tmp_path, cache, {}, unlinked_crates=("gone",))
    assert problems_of(tmp_path, cache, loaded) == [
        "demo: unlinked_crates names gone, which is not in the lock file"
    ]


def test_crate_licences_are_written(tmp_path: Path, cache: Path) -> None:
    files: dict[str, bytes] = {"LICENSE-MIT": LICENSE, "third_party/c/NOTICE": b"Thanks.\n"}
    crates: dict[str, bytes] = {
        "alpha": make_crate("alpha", files=files),
        "unused": make_crate("unused"),
    }
    loaded: Component = component(tmp_path, cache, crates, unlinked_crates=("unused",))
    dest: Path = tmp_path / "licenses"
    write_crate_licenses(loaded, cache, dest)
    assert files_in(dest) == [
        "CRATES",
        "crates/alpha-1.0.0/LICENSE-MIT",
        "crates/alpha-1.0.0/third_party__c__NOTICE",
    ]
    assert (dest / "crates/alpha-1.0.0/third_party__c__NOTICE").read_bytes() == b"Thanks.\n"
    assert (dest / "CRATES").read_text() == "alpha 1.0.0 MIT\n"


@pytest.mark.parametrize("name", ["../evil", "a b", ""])
def test_malformed_lock_entry_is_refused(tmp_path: Path, cache: Path, name: str) -> None:
    # The name becomes part of paths and of a URL.
    extra: str = f'\n[[package]]\nname = "{name}"\nversion = "1.0.0"\n'
    extra += f'source = "{REGISTRY}"\nchecksum = "{"0" * 64}"\n'
    loaded: Component = component(tmp_path, cache, {}, extra_lock=extra)
    with pytest.raises(SourceError, match="lock file has a bad entry"):
        locked_crates(loaded, cache)


def test_licenses_command_reports_every_crate_problem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_toolchain(tmp_path, allowed_licenses=["MIT"])
    cache: Path = tmp_path / ".ocs" / "sources"
    bad: dict[str, bytes] = {"alpha": make_crate("alpha", license="GPL-3.0-only")}
    write_rust(tmp_path / "components", cache, bad, directory="alpha")
    extra: str = '\n[[package]]\nname = "fnv"\nversion = "1.0.7"\n'
    extra += f'source = "git+https://example.org/fnv#{"f" * 40}"\n'
    write_rust(tmp_path / "components", cache, {}, directory="beta", extra_lock=extra)
    monkeypatch.chdir(tmp_path)
    assert main(["licenses"]) == 1
    errors: str = capsys.readouterr().err
    assert "alpha: crate alpha-1.0.0" in errors
    assert "beta: crate fnv-1.0.7" in errors
