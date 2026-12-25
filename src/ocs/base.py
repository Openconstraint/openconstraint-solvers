"""The Debian image under the runtime image: finds it, copies it to our registry and updates it."""

import re
import subprocess
from collections.abc import Callable
from pathlib import Path

from ocs.build import pull_if_possible
from ocs.engine import Engine
from ocs.keys import IMAGE
from ocs.manifest import load_toolchain

# The upstream tag that `update` follows. A new Debian release is our decision, not an update.
TAG: str = "13-slim"

DIGEST: re.Pattern[str] = re.compile(r"sha256:[0-9a-f]{64}")

Run = Callable[..., subprocess.CompletedProcess]


class BaseImageError(RuntimeError):
    """The base image cannot be looked up or copied."""


def copy_of(image: str) -> str:
    """Name our copy of the image. The digest is the same, so the content is too."""
    return f"{IMAGE}/base-image@{image.partition('@')[2]}"


def find(image: str, engine: Engine) -> str:
    """Return the name to build from: a local image, else our copy, else the image itself.

    The upstream registry limits anonymous pulls, which has stopped a run on GitHub. Our copy has
    no such limit, but can be missing or need a login, so the upstream image stays the fallback.
    """
    copy: str = copy_of(image)
    for name in (copy, image):
        if engine.exists(name):
            return name
    return copy if pull_if_possible(engine, copy) else image


def _skopeo(run: Run, *arguments: str) -> subprocess.CompletedProcess:
    try:
        return run(["skopeo", *arguments], capture_output=True, encoding="utf-8", errors="replace")
    except FileNotFoundError as error:
        raise BaseImageError("skopeo is not installed") from error


def _checked(done: subprocess.CompletedProcess, action: str) -> str:
    if done.returncode != 0:
        raise BaseImageError(f"could not {action}: {done.stderr.strip()}")
    return done.stdout.strip()


def update(path: Path, run: Run) -> bool:
    """Pin the newest base image in toolchains.toml. Return False if it is pinned already.

    The image is copied to our registry first, also when only the copy is missing. If anything
    fails, the file stays as it is.
    """
    pinned: str = load_toolchain(path).base_image
    name: str
    old: str
    name, _, old = pinned.partition("@")
    tag: str = f"docker://{name}:{TAG}"
    answer: subprocess.CompletedProcess = _skopeo(
        run, "inspect", "--retry-times", "3", "--no-tags", "--format", "{{.Digest}}", tag
    )
    new: str = _checked(answer, f"look up {tag}")
    if not DIGEST.fullmatch(new):
        raise BaseImageError(f"{tag}: {new!r} is not a digest")

    image: str = f"{name}@{new}"
    copy: str = copy_of(image)
    if _skopeo(run, "inspect", "--raw", f"docker://{copy}").returncode != 0:
        # The digest is that of the list for all platforms, so all of them are copied. An image
        # without a tag could be cleaned up as unused, so the copy gets one.
        target: str = f"docker://{copy.partition('@')[0]}:{new.removeprefix('sha256:')[:16]}"
        options: tuple[str, ...] = ("--all", "--preserve-digests", "--retry-times", "3")
        done: subprocess.CompletedProcess = _skopeo(
            run, "copy", *options, f"docker://{image}", target
        )
        _checked(done, f"copy {image}")
        print(f"copied to {copy}", flush=True)

    if new == old:
        return False
    text: str = path.read_text(encoding="utf-8")
    path.write_text(text.replace(pinned, image), encoding="utf-8")
    return True
