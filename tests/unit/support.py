"""Helpers that write small, valid projects for the unit tests."""

import io
import json
import tarfile
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NoReturn, TypedDict, Unpack

from ocs.containerengine import ContainerEngine, EngineError

SOLVER_KEYS: set[str] = {"id", "capabilities", "time_limit_grace"}
SOURCE_KEYS: set[str] = {
    "repo",
    "ref",
    "commit",
    "url",
    "sha256",
    "license_files",
    "license_exception",
}


class Changes(TypedDict, total=False):
    """Keys of component.toml to replace. Tests give wrong values too."""

    name: object
    version: object
    licenses: object
    needs: object
    repo: object
    ref: object
    commit: object
    url: object
    sha256: object
    license_files: object
    license_exception: object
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
    return json.dumps(value)


def _lines(table: Mapping[str, object]) -> str:
    return "".join(f"{key} = {_toml(value)}\n" for key, value in table.items())


def write(
    root: Path, directory: str = "demo", *, solver: bool = True, **changes: Unpack[Changes]
) -> Path:
    """Write a valid component with one source to root/directory, then apply the changes."""
    top: dict[str, object] = {
        "name": directory,
        "version": "1.2.3",
        "licenses": ["MIT"],
        "needs": [],
    }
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
    key: str
    value: object
    for key, value in changes.items():
        if key in SOURCE_KEYS:
            source[key] = value
        elif key in SOLVER_KEYS:
            table[key] = value
        else:
            top[key] = value
    text: str = _lines(top) + "\n[[source]]\n" + _lines(source)
    if solver:
        text += "\n[solver]\n" + _lines(table)
    path: Path = root / directory
    path.mkdir(parents=True, exist_ok=True)
    (path / "component.toml").write_text(text)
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


def make_archive() -> bytes:
    buffer: io.BytesIO = io.BytesIO()
    tar: tarfile.TarFile
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        info: tarfile.TarInfo = tarfile.TarInfo("demo-1.2.3/LICENSE")
        info.size = len(LICENSE)
        tar.addfile(info, io.BytesIO(LICENSE))
    return buffer.getvalue()


ARCHIVE: bytes = make_archive()


def files_in(directory: Path) -> list[str]:
    return sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file())


def _refuse(*arguments: object, **options: object) -> NoReturn:
    raise AssertionError("a test double must not run a command")


class FakeContainerEngine(ContainerEngine):
    """An engine whose images are entries in `local` and `registry`."""

    def __init__(self, local: Iterable[str] = (), registry: Iterable[str] = ()) -> None:
        super().__init__("podman", run=_refuse)
        self.local: set[str] = {self._name(tag) for tag in local}
        self.registry: set[str] = {self._name(tag) for tag in registry}
        self.registry_answers: bool = True
        self.built: list[str] = []
        self.pushed: list[str] = []
        self.contexts: dict[str, list[str]] = {}
        self.build_args: dict[str, Mapping[str, str] | None] = {}

    @staticmethod
    def _name(tag: str) -> str:
        return tag.rpartition("/")[2].partition(":")[0]

    def verify(self) -> None:
        pass

    def exists(self, tag: str) -> bool:
        return self._name(tag) in self.local

    def pull(self, tag: str) -> bool:
        if not self.registry_answers:
            raise EngineError("503 Service Unavailable")
        if self._name(tag) not in self.registry:
            return False
        self.local.add(self._name(tag))
        return True

    def build(
        self,
        context: Path,
        tag: str,
        *,
        target: str | None = None,
        build_args: Mapping[str, str] | None = None,
    ) -> None:
        name: str = self._name(tag)
        self.built.append(name)
        self.contexts[name] = files_in(context)
        self.build_args[name] = build_args
        self.local.add(name)

    def push(self, tag: str) -> None:
        self.pushed.append(self._name(tag))

    def export(self, tag: str, path: str, dest: Path) -> None:
        assert self.exists(tag) and path == "/dev-files"
        (dest / "lib").mkdir(parents=True)
        (dest / "lib" / f"lib{self._name(tag)}.a").write_text("x")
