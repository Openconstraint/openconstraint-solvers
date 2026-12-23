"""Helpers that write small, valid projects for the unit tests."""

import io
import json
import tarfile
from pathlib import Path

from ocs.engine import EngineError

SOLVER_KEYS = {"id", "capabilities", "time_limit_grace"}
SOURCE_KEYS = {"repo", "ref", "commit", "url", "sha256", "license_files", "license_exception"}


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


LICENSE = b"Do what you like.\n"


def make_archive() -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        info = tarfile.TarInfo("demo-1.2.3/LICENSE")
        info.size = len(LICENSE)
        tar.addfile(info, io.BytesIO(LICENSE))
    return buffer.getvalue()


ARCHIVE = make_archive()


def files_in(directory: Path) -> list[str]:
    return sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file())


class FakeEngine:
    """An engine whose images are entries in `local` and `registry`."""

    name = "podman"

    def __init__(self, local=(), registry=()):
        self.local = {self._name(tag) for tag in local}
        self.registry = {self._name(tag) for tag in registry}
        self.registry_answers = True
        self.built: list[str] = []
        self.pushed: list[str] = []
        self.contexts: dict[str, list[str]] = {}
        self.build_args: dict[str, dict] = {}

    @staticmethod
    def _name(tag: str) -> str:
        return tag.rpartition("/")[2].partition(":")[0]

    def verify(self):
        pass

    def exists(self, tag):
        return self._name(tag) in self.local

    def pull(self, tag):
        if not self.registry_answers:
            raise EngineError("503 Service Unavailable")
        if self._name(tag) not in self.registry:
            return False
        self.local.add(self._name(tag))
        return True

    def build(self, context, tag, *, target=None, build_args=None):
        name = self._name(tag)
        self.built.append(name)
        self.contexts[name] = files_in(context)
        self.build_args[name] = build_args
        self.local.add(name)

    def push(self, tag):
        self.pushed.append(self._name(tag))

    def export(self, tag, path, dest):
        assert self.exists(tag) and path == "/dev-files"
        (dest / "lib").mkdir(parents=True)
        (dest / "lib" / f"lib{self._name(tag)}.a").write_text("x")
