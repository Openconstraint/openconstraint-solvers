import subprocess
from io import BytesIO
from pathlib import Path
from typing import NoReturn

import pytest
from support import FakeContainerEngine, write_toolchain

from ocs.cli import main
from ocs.internal.manifest import load_toolchain
from ocs.internal.package.base import BaseImageError, copy_of, find, update

OLD: str = "sha256:" + "2" * 64  # the digest that write_toolchain pins
NEW: str = "sha256:" + "3" * 64
UPSTREAM: str = "quay.io/example/base"
AWS: str = "public.ecr.aws/docker/library/debian"
GOOGLE: str = "mirror.gcr.io/library/debian"
VULTR: str = "fra.vultrcr.com/docker.io/library/debian"
COPY: str = "ghcr.io/openconstraint/minizinc-solvers/base-image"


def test_the_copy_has_the_same_digest() -> None:
    # Equal digests are equal images, so it does not matter which registry answers.
    assert copy_of(f"{UPSTREAM}@{OLD}") == f"{COPY}@{OLD}"


@pytest.mark.parametrize("local", [f"{UPSTREAM}@{OLD}", f"{COPY}@{OLD}"])
def test_a_local_base_image_needs_no_registry(local: str) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=[local])
    engine.registry_answers = False
    assert find(f"{UPSTREAM}@{OLD}", engine) == local


def test_our_copy_is_used_before_the_upstream_image() -> None:
    engine: FakeContainerEngine = FakeContainerEngine(
        registry=[COPY + "@sha256", UPSTREAM + "@sha256"]
    )
    assert find(f"{UPSTREAM}@{OLD}", engine) == f"{COPY}@{OLD}"


@pytest.mark.parametrize("answers", [True, False])
def test_without_our_copy_the_upstream_image_is_used(answers: bool) -> None:
    # The copy needs a login, which most developers do not have.
    engine: FakeContainerEngine = FakeContainerEngine()
    engine.registry_answers = answers
    assert find(f"{UPSTREAM}@{OLD}", engine) == f"{UPSTREAM}@{OLD}"


class FakeSkopeo:
    """Knows the newest image, and which digests are copied already."""

    def __init__(
        self,
        newest: str,
        copied: tuple[str, ...] = (),
        failures: dict[str, str] | None = None,
    ) -> None:
        self.newest: str = newest
        self.copied: set[str] = set(copied)
        self.failures: dict[str, str] = failures or {}
        self.copies: list[list[str]] = []

    def __call__(self, command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        assert command[0] == "skopeo"
        source: str = command[-2] if command[1] == "copy" else command[-1]
        if source in self.failures:
            return subprocess.CompletedProcess(command, 1, "", self.failures[source])
        if command[1] == "copy":
            self.copies.append(command[2:])
        elif source in (
            f"docker://{UPSTREAM}:13-slim",
            f"docker://{AWS}:13-slim",
            f"docker://{GOOGLE}:13-slim",
        ):
            return subprocess.CompletedProcess(command, 0, self.newest + "\n", "")
        elif command[-1].rpartition("@")[2] not in self.copied:
            return subprocess.CompletedProcess(command, 1, "", "manifest unknown")
        return subprocess.CompletedProcess(command, 0, "", "")


def test_update_copies_the_new_image_and_pins_it(tmp_path: Path) -> None:
    path: Path = write_toolchain(tmp_path)
    before: str = path.read_text()
    skopeo: FakeSkopeo = FakeSkopeo(NEW, copied=(OLD,))
    assert update(path, skopeo) is True
    assert load_toolchain(path).base_image == f"{UPSTREAM}@{NEW}"
    assert path.read_text() == before.replace(OLD, NEW)
    copy: list[str]
    (copy,) = skopeo.copies
    assert copy[-2:] == [f"docker://{UPSTREAM}@{NEW}", f"docker://{COPY}:{'3' * 16}"]
    # The digest is that of a list for all platforms. A copy of one platform would have another.
    assert {"--all", "--preserve-digests"} <= set(copy)


@pytest.mark.parametrize(("copied", "copies"), [((OLD,), 0), ((), 1)])
def test_update_without_a_new_image_only_adds_a_missing_copy(
    tmp_path: Path, copied: tuple[str, ...], copies: int
) -> None:
    path: Path = write_toolchain(tmp_path)
    before: str = path.read_text()
    skopeo: FakeSkopeo = FakeSkopeo(OLD, copied=copied)
    assert update(path, skopeo) is False
    assert path.read_text() == before
    assert len(skopeo.copies) == copies


@pytest.mark.parametrize("ref", ["13-slim", NEW])
def test_update_changes_nothing_when_an_unrelated_registry_fails(tmp_path: Path, ref: str) -> None:
    path: Path = write_toolchain(tmp_path)
    before: str = path.read_text()
    source: str = f"docker://{UPSTREAM}:{ref}" if ref == "13-slim" else f"docker://{UPSTREAM}@{ref}"
    with pytest.raises(BaseImageError, match="toomanyrequests"):
        update(path, FakeSkopeo(NEW, failures={source: "toomanyrequests"}))
    assert path.read_text() == before


def test_update_falls_back_to_google_for_digest_and_copy(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path: Path = write_toolchain(tmp_path, base_image=f"{AWS}@{OLD}")
    skopeo: FakeSkopeo = FakeSkopeo(
        NEW, failures={f"docker://{AWS}:13-slim": "toomanyrequests: Data limit exceeded"}
    )

    assert update(path, skopeo) is True
    assert load_toolchain(path).base_image == f"{AWS}@{NEW}"
    copy: list[str]
    (copy,) = skopeo.copies
    assert copy[-2] == f"docker://{GOOGLE}@{NEW}"
    log: str = capsys.readouterr().out
    assert f"could not look up docker://{AWS}:13-slim: toomanyrequests" in log
    assert f"resolved docker://{GOOGLE}:13-slim to {NEW}" in log
    assert f"copied docker://{GOOGLE}@{NEW} to {COPY}@{NEW}" in log


def test_update_retries_copy_with_the_same_digest_on_google(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path: Path = write_toolchain(tmp_path, base_image=f"{AWS}@{OLD}")
    skopeo: FakeSkopeo = FakeSkopeo(NEW, failures={f"docker://{AWS}@{NEW}": "toomanyrequests"})

    assert update(path, skopeo) is True
    assert load_toolchain(path).base_image == f"{AWS}@{NEW}"
    copy: list[str]
    (copy,) = skopeo.copies
    assert copy[-2] == f"docker://{GOOGLE}@{NEW}"
    assert {"--all", "--preserve-digests"} <= set(copy)
    log: str = capsys.readouterr().out
    assert f"resolved docker://{AWS}:13-slim to {NEW}" in log
    assert f"could not copy docker://{AWS}@{NEW}: toomanyrequests" in log
    assert f"copied docker://{GOOGLE}@{NEW} to {COPY}@{NEW}" in log


def test_update_uses_vultr_for_the_digest_already_resolved_on_aws(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path: Path = write_toolchain(tmp_path, base_image=f"{AWS}@{OLD}")
    skopeo: FakeSkopeo = FakeSkopeo(
        NEW,
        failures={
            f"docker://{AWS}@{NEW}": "toomanyrequests",
            f"docker://{GOOGLE}@{NEW}": "manifest unknown",
        },
    )

    assert update(path, skopeo) is True
    assert load_toolchain(path).base_image == f"{AWS}@{NEW}"
    copy: list[str]
    (copy,) = skopeo.copies
    assert copy[-2] == f"docker://{VULTR}@{NEW}"
    assert {"--all", "--preserve-digests"} <= set(copy)
    log: str = capsys.readouterr().out
    assert f"could not copy docker://{GOOGLE}@{NEW}: manifest unknown" in log
    assert f"copied docker://{VULTR}@{NEW} to {COPY}@{NEW}" in log


def test_update_uses_official_index_digest_when_both_tag_lookups_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path: Path = write_toolchain(tmp_path, base_image=f"{AWS}@{OLD}")
    skopeo: FakeSkopeo = FakeSkopeo(
        OLD,
        failures={
            f"docker://{AWS}:13-slim": "toomanyrequests",
            f"docker://{GOOGLE}:13-slim": "manifest unknown",
        },
    )
    metadata: bytes = (
        f"## `debian:13-slim`\n\n```console\n$ docker pull debian@{NEW}\n```\n"
        f"\n### `debian:13-slim` - linux; amd64\n\n```console\n$ docker pull debian@{OLD}\n```\n"
    ).encode()
    monkeypatch.setattr("ocs.internal.package.base.urlopen", lambda url, timeout: BytesIO(metadata))

    assert update(path, skopeo) is True
    assert load_toolchain(path).base_image == f"{AWS}@{NEW}"
    copy: list[str]
    (copy,) = skopeo.copies
    assert copy[-2] == f"docker://{VULTR}@{NEW}"
    assert "falling back to Docker Official Images metadata" in capsys.readouterr().out


def test_update_never_uses_vultr_without_a_verified_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path: Path = write_toolchain(tmp_path, base_image=f"{AWS}@{OLD}")
    before: str = path.read_text()
    skopeo: FakeSkopeo = FakeSkopeo(
        NEW,
        failures={
            f"docker://{AWS}:13-slim": "toomanyrequests",
            f"docker://{GOOGLE}:13-slim": "manifest unknown",
        },
    )
    metadata: bytes = (
        f"## `debian:13-slim`\n\n### linux; amd64\n\n```console\n$ docker pull debian@{NEW}\n```\n"
    ).encode()
    monkeypatch.setattr("ocs.internal.package.base.urlopen", lambda url, timeout: BytesIO(metadata))

    with pytest.raises(BaseImageError, match="no official Debian index digest"):
        update(path, skopeo)
    assert path.read_text() == before
    assert skopeo.copies == []


def test_update_keeps_the_pin_if_no_registry_can_copy_the_resolved_digest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path: Path = write_toolchain(tmp_path, base_image=f"{AWS}@{OLD}")
    before: str = path.read_text()
    skopeo: FakeSkopeo = FakeSkopeo(
        NEW,
        failures={
            f"docker://{AWS}@{NEW}": "toomanyrequests",
            f"docker://{GOOGLE}@{NEW}": "manifest unknown",
            f"docker://{VULTR}@{NEW}": "manifest unknown",
        },
    )

    with pytest.raises(BaseImageError, match="fra.vultrcr.com.*manifest unknown"):
        update(path, skopeo)
    assert path.read_text() == before
    assert "toomanyrequests" in capsys.readouterr().out


def test_update_refuses_an_answer_that_is_not_a_digest(tmp_path: Path) -> None:
    path: Path = write_toolchain(tmp_path)
    with pytest.raises(BaseImageError, match="not a digest"):
        update(path, FakeSkopeo("latest"))


def test_update_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_toolchain(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("ocs.cli.subprocess.run", FakeSkopeo(NEW))
    assert main(["update-base-image"]) == 0
    assert NEW in capsys.readouterr().out
    assert load_toolchain(tmp_path / "toolchains.toml").base_image == f"{UPSTREAM}@{NEW}"


def test_update_command_reports_a_missing_skopeo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def run(command: list[str], **options: object) -> NoReturn:
        raise FileNotFoundError(command[0])

    write_toolchain(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("ocs.cli.subprocess.run", run)
    assert main(["update-base-image"]) == 1
    assert "error: skopeo is not installed" in capsys.readouterr().err
