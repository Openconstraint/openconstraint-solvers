"""The crates of a Cargo.lock: what is downloaded, vendored, checked and written as notices."""

import io
import json
import tarfile
from dataclasses import replace
from pathlib import Path

import pytest
from support import (
    LICENSE,
    REGISTRY,
    Server,
    files_in,
    license_text,
    lock_entry,
    make_crate,
    make_tar,
    sha256,
    vcs_info,
    write_rust,
    write_toolchain,
)

from ocs.cli import main
from ocs.internal.manifest import Component, Source, Toolchain, load_component, load_toolchain
from ocs.internal.sources import SourceError
from ocs.internal.strategies.rust import Crate, Rust, allows, check_dependencies, locked_crates

ALLOWED: set[str] = {"MIT", "Apache-2.0", "MPL-2.0", "Zlib", "Unicode-3.0"}


def component(
    tmp_path: Path,
    cache: Path,
    crates: dict[str, bytes],
    *,
    extra_lock: str = "",
    unlinked_crates: tuple[str, ...] = (),
    license_texts: tuple[dict[str, str], ...] = (),
) -> Component:
    path: Path = write_rust(
        tmp_path / "components",
        cache,
        crates,
        extra_lock=extra_lock,
        unlinked_crates=unlinked_crates,
        license_texts=license_texts,
    )
    return load_component(path)


def read_crates(loaded: Component, cache: Path) -> list[Crate]:
    return locked_crates(loaded, {"demo": cache / loaded.sources[0].sha256})


def check_crates(tmp_path: Path, cache: Path, loaded: Component) -> Rust:
    path: Path = write_toolchain(tmp_path, allowed_licenses=sorted(ALLOWED))
    toolchain: Toolchain = load_toolchain(path)
    archives: dict[str, Path] = {"demo": cache / loaded.sources[0].sha256}
    return check_dependencies(loaded, archives, toolchain, cache)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("MIT OR Apache-2.0", True),
        ("MIT/Apache-2.0", True),  # the old spelling of OR
        ("Unlicense OR MIT", True),
        ("Apache-2.0 WITH LLVM-exception", True),  # an exception only adds permissions
        ("MIT WITH", False),
        ("MIT WITH (", False),
        ("MIT WITH )", False),
        ("MIT WITH AND", False),
        ("MIT WITH OR", False),
        ("MIT WITH WITH", False),
        ("MIT OR (MIT WITH OR)", False),
        ("MIT OR (GPL-3.0-only AND MIT)", True),
        ("GPL-3.0-only AND MIT OR Apache-2.0", True),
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
    assert [c.directory for c in read_crates(loaded, cache)] == ["alpha-1.0.0", "beta-1.0.0"]


def test_vendor_writes_what_cargo_expects(tmp_path: Path, cache: Path) -> None:
    data: bytes = make_crate("alpha")
    loaded: Component = component(tmp_path, cache, {"alpha": data})
    check_crates(tmp_path, cache, loaded).prepare_dependencies(tmp_path / "vendor")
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
    monkeypatch.setattr("ocs.internal.strategies.rust.URL", url)
    server.files["/alpha/alpha-1.0.0.crate"] = data
    check_crates(tmp_path, cache, loaded)
    assert server.requests == ["/alpha/alpha-1.0.0.crate"]


def test_wrong_checksum_is_refused(
    tmp_path: Path, cache: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    data: bytes = make_crate("alpha")
    loaded: Component = component(tmp_path, cache, {"alpha": data})
    (cache / sha256(data)).unlink()
    monkeypatch.setattr("ocs.internal.strategies.rust.URL", server.url + "/{name}-{version}.crate")
    server.files["/alpha-1.0.0.crate"] = make_crate("alpha", license="Apache-2.0")
    with pytest.raises(SourceError, match=f"expected {sha256(data)}"):
        check_crates(tmp_path, cache, loaded)


@pytest.mark.parametrize("path", ["beta-1.0.0/src/lib.rs", "alpha-1.0.0/../beta-1.0.0/src/lib.rs"])
def test_a_crate_cannot_write_into_another_directory(
    tmp_path: Path, cache: Path, path: str
) -> None:
    top: str
    file: str
    _: str
    top, _, file = path.partition("/")
    loaded: Component = component(tmp_path, cache, {"alpha": make_tar(top, {file: b""})})
    with pytest.raises(SourceError, match="alpha-1.0.0: invalid archive entry"):
        check_crates(tmp_path, cache, loaded)


@pytest.mark.parametrize("kind", [tarfile.SYMTYPE, tarfile.LNKTYPE], ids=["symbolic", "hard"])
def test_a_crate_cannot_contain_links(tmp_path: Path, cache: Path, kind: bytes) -> None:
    # A file below a link to another crate would be written into that crate.
    buffer: io.BytesIO = io.BytesIO()
    tar: tarfile.TarFile
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        link: tarfile.TarInfo = tarfile.TarInfo("alpha-1.0.0/link")
        link.type = kind
        link.linkname = "../beta-1.0.0"
        tar.addfile(link)
    loaded: Component = component(tmp_path, cache, {"alpha": buffer.getvalue()})
    with pytest.raises(SourceError, match="alpha-1.0.0: invalid archive entry"):
        check_crates(tmp_path, cache, loaded)


@pytest.mark.parametrize(
    ("origin", "pinned"),
    [
        ("fnv?branch=main#" + "b" * 40, True),
        ("fnv#" + "b" * 40, True),
        ("other?branch=main#" + "b" * 40, False),
        ("fnv#" + "f" * 40, False),
        ("fnv#" + "a" * 40, False),  # The commit belongs to demo.
        ("fnv#" + "b" * 7, False),
        ("fnv?branch=main", False),
    ],
)
def test_git_dependency_needs_a_pinned_source(
    tmp_path: Path, cache: Path, origin: str, pinned: bool
) -> None:
    extra: str = lock_entry("fnv", f"git+https://example.org/{origin}", version="1.0.7")
    loaded: Component = component(tmp_path, cache, {}, extra_lock=extra)
    fnv: Source = replace(
        loaded.sources[0], name="fnv", repo="https://example.org/fnv", commit="b" * 40
    )
    loaded = replace(loaded, sources=(*loaded.sources, fnv))
    if pinned:
        assert read_crates(loaded, cache) == []
    else:
        with pytest.raises(SourceError, match=r"fnv.*no \[\[source\]\]"):
            read_crates(loaded, cache)


def test_unknown_registry_is_refused(tmp_path: Path, cache: Path) -> None:
    extra: str = lock_entry("odd", "registry+https://example.org/index")
    loaded: Component = component(tmp_path, cache, {}, extra_lock=extra)
    with pytest.raises(SourceError, match="odd.*example.org"):
        read_crates(loaded, cache)


@pytest.mark.parametrize("checksum", ["abc", 42])
def test_invalid_checksum_in_lock_file(tmp_path: Path, cache: Path, checksum: object) -> None:
    extra: str = lock_entry("alpha", REGISTRY, checksum=checksum)
    loaded: Component = component(tmp_path, cache, {}, extra_lock=extra)
    with pytest.raises(SourceError, match="Cargo.lock.*bad entry"):
        read_crates(loaded, cache)


def test_conflicting_crate_pins_are_rejected(tmp_path: Path, cache: Path) -> None:
    extra: str = lock_entry("alpha", REGISTRY, checksum="0" * 64)
    loaded: Component = component(tmp_path, cache, {"alpha": make_crate("alpha")}, extra_lock=extra)
    with pytest.raises(SourceError, match="conflicting checksums for alpha-1.0.0"):
        read_crates(loaded, cache)


@pytest.mark.parametrize("manifest", [b"[broken", b""], ids=["damaged", "empty"])
def test_invalid_crate_manifest_names_the_file(
    tmp_path: Path, cache: Path, manifest: bytes
) -> None:
    data: bytes = make_crate("alpha", files={"Cargo.toml": manifest})
    loaded: Component = component(tmp_path, cache, {"alpha": data})
    with pytest.raises(SourceError, match="alpha-1.0.0/Cargo.toml"):
        check_crates(tmp_path, cache, loaded)


def test_lock_file_must_be_in_the_archive(tmp_path: Path, cache: Path) -> None:
    path: Path = write_rust(tmp_path / "components", cache, {}) / "sources.lock.toml"
    path.write_text(path.read_text().replace('"Cargo.lock"', '"rust/Cargo.lock"'))
    with pytest.raises(SourceError, match="rust/Cargo.lock is not in the archive"):
        read_crates(load_component(path.parent), cache)


@pytest.mark.parametrize(
    ("license", "message"),
    [("GPL-3.0-only", "GPL-3.0-only"), (None, "no licence expression")],
)
def test_forbidden_licence_is_a_problem(
    tmp_path: Path, cache: Path, license: str | None, message: str
) -> None:
    crates: dict[str, bytes] = {"alpha": make_crate("alpha", license=license)}
    loaded: Component = component(tmp_path, cache, crates)
    with pytest.raises(SourceError, match=f"demo: crate alpha-1.0.0.*{message}"):
        check_crates(tmp_path, cache, loaded)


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
        {"licenses/NOTICE": b"Thanks.\n"},
        # Neither do the licences of code from others.
        {"LICENSE-THIRD-PARTY": LICENSE},
        {"licenses/3rdparty/MIT.txt": LICENSE},
    ],
    ids=[
        *("none", "nested", "source", "notice", "copyright"),
        *("notice-in-directory", "third-party", "third-party-in-directory"),
    ],
)
def test_missing_licence_text_is_a_problem(
    tmp_path: Path, cache: Path, files: dict[str, bytes]
) -> None:
    loaded: Component = component(tmp_path, cache, {"alpha": make_crate("alpha", files=files)})
    with pytest.raises(SourceError, match="demo: crate alpha-1.0.0 has no licence text"):
        check_crates(tmp_path, cache, loaded)


@pytest.mark.parametrize(
    "name", ["LICENSE-MIT", "license.txt", "COPYING", "UNLICENSE", "LICENSES/MIT.txt"]
)
def test_licence_text_is_found(tmp_path: Path, cache: Path, name: str) -> None:
    crates: dict[str, bytes] = {"alpha": make_crate("alpha", files={name: LICENSE})}
    loaded: Component = component(tmp_path, cache, crates)
    check_crates(tmp_path, cache, loaded)


def test_unlinked_crate_needs_no_licence_text(tmp_path: Path, cache: Path) -> None:
    crates: dict[str, bytes] = {"alpha": make_crate("alpha", files={})}
    loaded: Component = component(tmp_path, cache, crates, unlinked_crates=("alpha",))
    check_crates(tmp_path, cache, loaded)


def test_unlinked_crate_must_be_in_the_lock_file(tmp_path: Path, cache: Path) -> None:
    loaded: Component = component(tmp_path, cache, {}, unlinked_crates=("gone",))
    with pytest.raises(SourceError, match="unlinked_crates names gone"):
        check_crates(tmp_path, cache, loaded)


def test_pinned_text_is_downloaded_and_written(
    tmp_path: Path, cache: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The crate carries only the licence of code from others, as pindakaas-cadical does.
    files: dict[str, bytes] = {"vendor/c/LICENSE": b"Theirs.\n", **vcs_info()}
    loaded: Component = component(
        tmp_path,
        cache,
        {"alpha": make_crate("alpha", files=files)},
        license_texts=(license_text(path="doc/LICENSE"),),
    )
    monkeypatch.setattr(
        "ocs.internal.strategies.rust.TEXT_URL", server.url + "/{repo}/{commit}/{path}"
    )
    server.files[f"/example/alpha/{'d' * 40}/doc/LICENSE"] = LICENSE
    dest: Path = tmp_path / "licenses"
    dest.mkdir()
    statement: str = check_crates(tmp_path, cache, loaded).write_notices(dest)
    directory: Path = dest / "crates/alpha-1.0.0"
    assert files_in(directory) == ["doc__LICENSE", "vendor__c__LICENSE"]
    assert (directory / "doc__LICENSE").read_bytes() == LICENSE
    origin: str = f"https://github.com/example/alpha at {'d' * 40}"
    assert f"The licence text of alpha 1.0.0 is doc/LICENSE from\n{origin}.\n" in statement


@pytest.mark.parametrize(
    ("files", "commit"),
    [(vcs_info("e" * 40), "e" * 40), ({}, "which is not recorded")],
    ids=["other", "unknown"],
)
def test_text_from_another_commit_needs_a_reason(
    tmp_path: Path, cache: Path, files: dict[str, bytes], commit: str
) -> None:
    crates: dict[str, bytes] = {"alpha": make_crate("alpha", files=files)}
    loaded: Component = component(tmp_path, cache, crates, license_texts=(license_text(),))
    (cache / sha256(LICENSE)).write_bytes(LICENSE)
    with pytest.raises(SourceError, match=f"alpha-1.0.0.*the crate's commit, {commit}, so.*reason"):
        check_crates(tmp_path, cache, loaded)

    reason: str = "The file was lost when the crate moved."
    loaded = component(tmp_path, cache, crates, license_texts=(license_text(reason=reason),))
    dest: Path = tmp_path / "licenses"
    dest.mkdir()
    assert reason in check_crates(tmp_path, cache, loaded).write_notices(dest)


@pytest.mark.parametrize(
    ("version", "files", "unlinked"),
    [("1.0.1", {}, ()), ("1.0.0", {"LICENSE": LICENSE}, ()), ("1.0.0", {}, ("alpha",))],
    ids=["other-version", "crate-has-text", "unlinked"],
)
def test_unused_text_is_a_problem(
    tmp_path: Path, cache: Path, version: str, files: dict[str, bytes], unlinked: tuple[str, ...]
) -> None:
    loaded: Component = component(
        tmp_path,
        cache,
        {"alpha": make_crate("alpha", files=files | vcs_info())},
        unlinked_crates=unlinked,
        license_texts=(license_text(version=version),),
    )
    (cache / sha256(LICENSE)).write_bytes(LICENSE)
    with pytest.raises(SourceError, match=f"license_texts has alpha-{version}, which needs none"):
        check_crates(tmp_path, cache, loaded)


def test_crate_licences_are_written(tmp_path: Path, cache: Path) -> None:
    files: dict[str, bytes] = {"LICENSE-MIT": LICENSE, "third_party/c/NOTICE": b"Thanks.\n"}
    crates: dict[str, bytes] = {
        "alpha": make_crate("alpha", files=files),
        "unused": make_crate("unused"),
    }
    loaded: Component = component(tmp_path, cache, crates, unlinked_crates=("unused",))
    dest: Path = tmp_path / "licenses"
    dest.mkdir()
    check_crates(tmp_path, cache, loaded).write_notices(dest)
    assert files_in(dest) == [
        "CRATES",
        "crates/alpha-1.0.0/LICENSE-MIT",
        "crates/alpha-1.0.0/third_party__c__NOTICE",
    ]
    assert (dest / "crates/alpha-1.0.0/third_party__c__NOTICE").read_bytes() == b"Thanks.\n"
    assert (dest / "CRATES").read_text() == "alpha 1.0.0 MIT\n"


@pytest.mark.parametrize(
    "entry",
    [
        'name = "../evil"\nversion = "1.0.0"',
        'name = "a b"\nversion = "1.0.0"',
        'name = ""\nversion = "1.0.0"',
        'name = "odd"\nversion = "1/0"',
        'name = "odd"\nversion = "1.0.0"\nsource = 1',
    ],
    ids=["name-path", "name-space", "name-empty", "version", "source"],
)
def test_malformed_lock_entry_is_refused(tmp_path: Path, cache: Path, entry: str) -> None:
    # The name and version become parts of paths and of a URL.
    extra: str = f"\n[[package]]\n{entry}\n"
    loaded: Component = component(tmp_path, cache, {}, extra_lock=extra)
    with pytest.raises(SourceError, match="lock file has a bad entry"):
        read_crates(loaded, cache)


def test_licenses_command_reports_every_crate_problem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_toolchain(tmp_path, allowed_licenses=["MIT"])
    cache: Path = tmp_path / ".ocs" / "sources"
    bad: dict[str, bytes] = {"alpha": make_crate("alpha", license="GPL-3.0-only")}
    write_rust(tmp_path / "components", cache, bad, directory="alpha")
    extra: str = lock_entry("fnv", "git+https://example.org/fnv#" + "f" * 40, version="1.0.7")
    write_rust(tmp_path / "components", cache, {}, directory="beta", extra_lock=extra)
    monkeypatch.chdir(tmp_path)
    assert main(["licenses"]) == 1
    errors: str = capsys.readouterr().err
    assert "alpha: crate alpha-1.0.0" in errors
    assert "beta: Cargo.lock: crate fnv-1.0.7" in errors
