import subprocess
from pathlib import Path

import pytest
from support import FakeEngine, write_toolchain

from ocs.base import BaseImageError, copy_of, find, update
from ocs.cli import main
from ocs.manifest import load_toolchain

OLD: str = "sha256:" + "2" * 64  # the digest that write_toolchain pins
NEW: str = "sha256:" + "3" * 64
UPSTREAM: str = "quay.io/example/base"
COPY: str = "ghcr.io/openconstraint/minizinc-solvers/base-image"


def test_the_copy_has_the_same_digest():
    # Equal digests are equal images, so it does not matter which registry answers.
    assert copy_of(f"{UPSTREAM}@{OLD}") == f"{COPY}@{OLD}"


@pytest.mark.parametrize("local", [f"{UPSTREAM}@{OLD}", f"{COPY}@{OLD}"])
def test_a_local_base_image_needs_no_registry(local):
    engine: FakeEngine = FakeEngine(local=[local])
    engine.registry_answers = False
    assert find(f"{UPSTREAM}@{OLD}", engine) == local


def test_our_copy_is_used_before_the_upstream_image():
    engine: FakeEngine = FakeEngine(registry=[COPY + "@sha256", UPSTREAM + "@sha256"])
    assert find(f"{UPSTREAM}@{OLD}", engine) == f"{COPY}@{OLD}"


@pytest.mark.parametrize("answers", [True, False])
def test_without_our_copy_the_upstream_image_is_used(answers):
    # The copy needs a login, which most developers do not have.
    engine: FakeEngine = FakeEngine()
    engine.registry_answers = answers
    assert find(f"{UPSTREAM}@{OLD}", engine) == f"{UPSTREAM}@{OLD}"


class FakeSkopeo:
    """Knows the newest image, and which digests are copied already."""

    def __init__(self, newest: str, copied: tuple[str, ...] = (), broken: str = ""):
        self.newest: str = newest
        self.copied: set[str] = set(copied)
        self.broken: str = broken
        self.copies: list[list[str]] = []

    def __call__(self, command: list[str], **options) -> subprocess.CompletedProcess:
        assert command[0] == "skopeo"
        if command[1] == self.broken:
            return subprocess.CompletedProcess(command, 1, "", "toomanyrequests")
        if command[1] == "copy":
            self.copies.append(command[2:])
        elif command[-1] == f"docker://{UPSTREAM}:13-slim":
            return subprocess.CompletedProcess(command, 0, self.newest + "\n", "")
        elif command[-1].rpartition("@")[2] not in self.copied:
            return subprocess.CompletedProcess(command, 1, "", "manifest unknown")
        return subprocess.CompletedProcess(command, 0, "", "")


def test_update_copies_the_new_image_and_pins_it(tmp_path):
    path: Path = write_toolchain(tmp_path)
    before: str = path.read_text()
    skopeo: FakeSkopeo = FakeSkopeo(NEW, copied=(OLD,))
    assert update(path, skopeo) is True
    assert load_toolchain(path).base_image == f"{UPSTREAM}@{NEW}"
    assert path.read_text() == before.replace(OLD, NEW)
    (copy,) = skopeo.copies
    assert copy[-2:] == [f"docker://{UPSTREAM}@{NEW}", f"docker://{COPY}:{'3' * 16}"]
    # The digest is that of a list for all platforms. A copy of one platform would have another.
    assert {"--all", "--preserve-digests"} <= set(copy)


@pytest.mark.parametrize(("copied", "copies"), [((OLD,), 0), ((), 1)])
def test_update_without_a_new_image_only_adds_a_missing_copy(tmp_path, copied, copies):
    path: Path = write_toolchain(tmp_path)
    before: str = path.read_text()
    skopeo: FakeSkopeo = FakeSkopeo(OLD, copied=copied)
    assert update(path, skopeo) is False
    assert path.read_text() == before
    assert len(skopeo.copies) == copies


@pytest.mark.parametrize("broken", ["inspect", "copy"])
def test_update_changes_nothing_when_a_registry_fails(tmp_path, broken):
    path: Path = write_toolchain(tmp_path)
    before: str = path.read_text()
    with pytest.raises(BaseImageError, match="toomanyrequests"):
        update(path, FakeSkopeo(NEW, broken=broken))
    assert path.read_text() == before


def test_update_refuses_an_answer_that_is_not_a_digest(tmp_path):
    path: Path = write_toolchain(tmp_path)
    with pytest.raises(BaseImageError, match="not a digest"):
        update(path, FakeSkopeo("latest"))


def test_update_command(tmp_path, monkeypatch, capsys):
    write_toolchain(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("ocs.cli.subprocess.run", FakeSkopeo(NEW))
    assert main(["update-base-image"]) == 0
    assert NEW in capsys.readouterr().out
    assert load_toolchain(tmp_path / "toolchains.toml").base_image == f"{UPSTREAM}@{NEW}"
