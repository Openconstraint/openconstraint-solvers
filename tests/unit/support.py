"""Helpers that write small, valid projects for the unit tests."""

import hashlib
import io
import json
import subprocess
import tarfile
from collections.abc import Iterable, Mapping, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TypedDict, Unpack

import pytest

from ocs.internal.engine import ContainerEngine

SOLVER_KEYS: set[str] = {"id", "capabilities", "time_limit_grace"}
SOURCE_KEYS: set[str] = {
    "repo",
    "ref",
    "commit",
    "url",
    "sha256",
    "license_files",
}


class Changes(TypedDict, total=False):
    """Fields to replace in the component or its source lock, including invalid values."""

    version: object
    build_system: object
    rust: object
    java: object
    licenses: object
    needs: object
    repo: object
    ref: object
    commit: object
    url: object
    sha256: object
    license_files: object
    id: object
    capabilities: object
    time_limit_grace: object
    extra_key: object  # a key that no component has


class Pins(TypedDict):
    """The keys that point a component at the test archive."""

    sha256: str
    license_files: dict[str, str]


def _toml(value: object) -> str:
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)} = {_toml(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(map(_toml, value)) + "]"
    return json.dumps(value)


def _lines(table: Mapping[str, object]) -> str:
    return "".join(f"{key} = {_toml(value)}\n" for key, value in table.items())


def write(
    root: Path, directory: str = "demo", *, solver: bool = True, **changes: Unpack[Changes]
) -> Path:
    """Write a valid component with one source to root/directory, then apply the changes."""
    top: dict[str, object] = {"version": "1.2.3", "licenses": ["MIT"]}
    source: dict[str, object] = {
        "name": "demo",
        "repo": "https://example.org/demo",
        "ref": "v1.2.3",
        "commit": "a" * 40,
        "url": "https://example.org/demo.tar.gz",
        "sha256": "b" * 64,
        "license_files": {"LICENSE": "c" * 64},
    }
    table: dict[str, object] = {"id": "org.example.demo", "capabilities": ["all_solutions"]}
    lock: dict[str, object] = {}
    key: str
    value: object
    for key, value in changes.items():
        if key in SOURCE_KEYS:
            source[key] = value
        elif key in SOLVER_KEYS:
            table[key] = value
        elif key in ("rust", "java"):
            lock[key] = value
        else:
            top[key] = value
    text: str = _lines(top)
    if solver:
        text += "\n[solver]\n" + _lines(table)
    path: Path = root / directory
    path.mkdir(parents=True, exist_ok=True)
    (path / "component.toml").write_text(text)
    (path / "sources.lock.toml").write_text(_lines(lock) + "[[source]]\n" + _lines(source))
    return path


def write_toolchain(root: Path, **changes: object) -> Path:
    table: dict[str, object] = {
        "build_image": "quay.io/example/build@sha256:" + "1" * 64,
        "base_image": "quay.io/example/base@sha256:" + "2" * 64,
        "platform": "linux-amd64",
        "cpu_baseline": "x86-64",
        "allowed_licenses": ["MIT", "EPL-2.0"],
    }
    path: Path = root / "toolchains.toml"
    path.write_text(_lines(table | changes))
    return path


LICENSE: bytes = b"Do what you like.\n"


def make_tar(top: str, files: Mapping[str, bytes]) -> bytes:
    """A .tar.gz with the files below one directory, as GitHub and crates.io make them."""
    buffer: io.BytesIO = io.BytesIO()
    tar: tarfile.TarFile
    # mtime 0 in the gzip header would need gzip itself; the tests take each hash from the bytes.
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        name: str
        data: bytes
        for name, data in files.items():
            info: tarfile.TarInfo = tarfile.TarInfo(f"{top}/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


ARCHIVE: bytes = make_tar("demo-1.2.3", {"LICENSE": LICENSE})


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


REGISTRY: str = "registry+https://github.com/rust-lang/crates.io-index"


def make_crate(
    name: str,
    *,
    license: str | None = "MIT",
    files: Mapping[str, bytes] | None = None,
) -> bytes:
    """A crate of version 1.0.0, with a file LICENSE unless other files are given."""
    manifest: str = f'[package]\nname = "{name}"\nversion = "1.0.0"\n'
    if license is not None:
        manifest += f'license = "{license}"\n'
    content: dict[str, bytes] = {"Cargo.toml": manifest.encode(), "src/lib.rs": b""}
    content |= {"LICENSE": LICENSE} if files is None else files
    return make_tar(f"{name}-1.0.0", content)


def lock_entry(name: str, source: str, *, version: str = "1.0.0", checksum: object = None) -> str:
    """A package of a Cargo.lock. The checksum is written as the TOML value that it is."""
    entry: str = f'\n[[package]]\nname = "{name}"\nversion = "{version}"\nsource = "{source}"\n'
    if checksum is not None:
        entry += f"checksum = {_toml(checksum)}\n"
    return entry


def write_rust(
    root: Path,
    cache: Path,
    crates: Mapping[str, bytes],
    *,
    directory: str = "demo",
    extra_lock: str = "",
    unlinked_crates: Sequence[str] = (),
    license_texts: Sequence[Mapping[str, str]] = (),
) -> Path:
    """Write a component with a Cargo.lock. Its archive and its crates are already in the cache."""
    lock: str = 'version = 4\n\n[[package]]\nname = "solver"\nversion = "0.1.0"\n'
    name: str
    data: bytes
    for name, data in crates.items():
        lock += lock_entry(name, REGISTRY, checksum=sha256(data))
    archive: bytes = make_tar(
        "demo-1.2.3", {"LICENSE": LICENSE, "Cargo.lock": (lock + extra_lock).encode()}
    )
    rust: dict[str, object] = {
        "cargo_locks": {"demo": "Cargo.lock"},
        "unlinked_crates": list(unlinked_crates),
    }
    if license_texts:
        rust["license_texts"] = [dict(text) for text in license_texts]
    cache.mkdir(parents=True, exist_ok=True)
    for data in (archive, *crates.values()):
        (cache / sha256(data)).write_bytes(data)
    return write(
        root,
        directory,
        sha256=sha256(archive),
        license_files={"LICENSE": sha256(LICENSE)},
        build_system="rust",
        rust=rust,
    )


def license_text(**changes: str) -> dict[str, str]:
    """A licence text for alpha 1.0.0, from the commit that vcs_info() names."""
    return {
        "crate": "alpha",
        "version": "1.0.0",
        "repo": "https://github.com/example/alpha",
        "commit": "d" * 40,
        "path": "LICENSE",
        "sha256": sha256(LICENSE),
    } | changes


def vcs_info(commit: str = "d" * 40) -> dict[str, bytes]:
    """The file in which cargo records the commit that a crate was made from."""
    return {".cargo_vcs_info.json": json.dumps({"git": {"sha1": commit}}).encode()}


def jar_pin(data: bytes = b"classes", **changes: object) -> dict[str, object]:
    """A jar alpha 1.0.0 with this content, for [[java.jars]]."""
    return {
        "group": "org.example.tools",
        "artifact": "alpha",
        "version": "1.0.0",
        "sha256": sha256(data),
        "license": "MIT",
        "repo": "https://github.com/example/alpha",
        "commit": "d" * 40,
        "license_files": {"LICENSE": sha256(LICENSE)},
    } | changes


def write_java(root: Path, *jars: Mapping[str, object], directory: str = "demo") -> Path:
    """Write a component with these jars."""
    java: dict[str, object] = {"jars": [dict(jar) for jar in jars]}
    return write(root, directory, build_system="java", java=java)


class Server:
    """Serves the bytes in `files`, and remembers which paths were asked for."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.promised_length: int | None = None
        self.requests: list[str] = []
        server: Server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                server.requests.append(self.path)
                body: bytes | None = server.files.get(self.path)
                self.send_response(200 if body is not None else 404)
                self.send_header("Content-Length", str(server.promised_length or len(body or b"")))
                self.end_headers()
                self.wfile.write(body or b"")

            def log_message(self, format: str, *args: object) -> None:
                pass

        self.http: ThreadingHTTPServer = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url: str = f"http://127.0.0.1:{self.http.server_port}"


def files_in(directory: Path) -> list[str]:
    return sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file())


def write_script(path: Path, body: str) -> Path:
    """Write an executable shell script, for a test to run in place of a program."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(0o755)
    return path


class FakeContainerEngine(ContainerEngine):
    """An engine whose images are entries in `local` and `registry`."""

    def __init__(self, local: Iterable[str] = (), registry: Iterable[str] = ()) -> None:
        super().__init__("podman", run=self._pull)
        self.local: set[str] = {self._name(tag) for tag in local}
        self.registry: set[str] = {self._name(tag) for tag in registry}
        self.registry_answers: bool = True
        self.verified: int = 0
        self.built: list[str] = []
        self.uncached: list[str] = []
        self.pulls: list[str] = []
        self.pushed: list[str] = []
        self.contexts: dict[str, dict[str, bytes]] = {}
        self.build_args: dict[str, Mapping[str, str] | None] = {}

    @staticmethod
    def _name(tag: str) -> str:
        return tag.rpartition("/")[2].partition(":")[0]

    def verify(self) -> None:
        self.verified += 1

    def exists(self, tag: str) -> bool:
        return self._name(tag) in self.local

    def _pull(self, command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        """Answer `pull`, the only command that is not replaced by a method here."""
        assert command[1] == "pull", "a test double must not run a command"
        name: str = self._name(command[2])
        self.pulls.append(name)
        if not self.registry_answers:
            return subprocess.CompletedProcess(command, 1, "", "503 Service Unavailable")
        if name not in self.registry:
            return subprocess.CompletedProcess(command, 1, "", "manifest unknown")
        self.local.add(name)
        return subprocess.CompletedProcess(command, 0, "", "")

    def build(
        self,
        context: Path,
        tag: str,
        *,
        target: str | None = None,
        build_args: Mapping[str, str] | None = None,
        no_cache: bool = False,
    ) -> None:
        name: str = self._name(tag)
        self.built.append(name)
        if no_cache:
            self.uncached.append(name)
        self.contexts[name] = {file: (context / file).read_bytes() for file in files_in(context)}
        self.build_args[name] = build_args
        self.local.add(name)

    def push(self, tag: str) -> None:
        self.pushed.append(tag)

    def export(self, tag: str, path: str, dest: Path) -> None:
        assert self.exists(tag) and path == "/dev-files"
        (dest / "lib").mkdir(parents=True)
        (dest / "lib" / f"lib{self._name(tag)}.a").write_text("x")


class ExactTagEngine(FakeContainerEngine):
    """Compare whole tags, including the version and build key, and not only image names."""

    @staticmethod
    def _name(tag: str) -> str:
        return tag


def use_engine(monkeypatch: pytest.MonkeyPatch, engine: ContainerEngine) -> None:
    """Make every command open this engine, whatever name it asks for."""
    monkeypatch.setattr("ocs.internal.engine.ContainerEngine", lambda name: engine)


def add_rust(root: Path, license: str = "MIT") -> None:
    """A component "rusty" with one crate, "alpha"."""
    cache: Path = root / ".ocs" / "sources"
    path: Path = write_rust(
        root / "components",
        cache,
        {"alpha": make_crate("alpha", license=license)},
        directory="rusty",
    )
    (path / "Containerfile").write_text("FROM scratch\n")
