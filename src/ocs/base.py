"""The Debian image under the runtime image: finds it, copies it to our registry and updates it."""

import re
import subprocess
from collections.abc import Callable
from http.client import HTTPException, HTTPResponse
from pathlib import Path
from urllib.request import urlopen

from ocs.build import pull_if_possible
from ocs.containerengine import ContainerEngine
from ocs.keys import IMAGE
from ocs.manifest import load_toolchain

# The upstream tag that `update` follows. A new Debian release is our decision, not an update.
TAG: str = "13-slim"
AWS_DEBIAN: str = "public.ecr.aws/docker/library/debian"
GOOGLE_DEBIAN: str = "mirror.gcr.io/library/debian"
VULTR_DEBIAN: str = "fra.vultrcr.com/docker.io/library/debian"
DEBIAN_SOURCES: tuple[str, ...] = (AWS_DEBIAN, GOOGLE_DEBIAN, VULTR_DEBIAN)
OFFICIAL_METADATA: str = (
    "https://raw.githubusercontent.com/docker-library/repo-info/refs/heads/master/"
    f"repos/debian/remote/{TAG}.md"
)

DIGEST: re.Pattern[str] = re.compile(r"sha256:[0-9a-f]{64}")

type Run = Callable[..., subprocess.CompletedProcess[str]]


class BaseImageError(RuntimeError):
    """The base image cannot be looked up or copied."""


def copy_of(image: str) -> str:
    """Name our copy of the image. The digest is the same, so the content is too."""
    return f"{IMAGE}/base-image@{image.partition('@')[2]}"


def find(image: str, engine: ContainerEngine) -> str:
    """Return the name to build from: a local image, else our copy, else the image itself.

    The upstream registry limits anonymous pulls, which has stopped a run on GitHub. Our copy has
    no such limit, but can be missing or need a login, so the upstream image stays the fallback.
    """
    copy: str = copy_of(image)
    name: str
    for name in (copy, image):
        if engine.exists(name):
            return name
    return copy if pull_if_possible(engine, copy) else image


def _skopeo(run: Run, *arguments: str) -> subprocess.CompletedProcess[str]:
    try:
        return run(["skopeo", *arguments], capture_output=True, encoding="utf-8", errors="replace")
    except FileNotFoundError as error:
        raise BaseImageError("skopeo is not installed") from error


def _checked(done: subprocess.CompletedProcess[str], action: str) -> str:
    if done.returncode != 0:
        raise BaseImageError(f"could not {action}: {done.stderr.strip()}")
    return done.stdout.strip()


def _official_digest() -> str:
    response: HTTPResponse
    try:
        with urlopen(OFFICIAL_METADATA, timeout=15) as response:
            header: str = response.read(1024).decode("utf-8", errors="replace")
    except (OSError, HTTPException) as error:
        raise BaseImageError(f"could not read official Debian digest: {error}") from error

    # The first block describes the whole image index. Later blocks describe individual platforms.
    match: re.Match[str] | None = re.match(
        rf"## `debian:{TAG}`\s+```console\s+\$ docker pull debian@({DIGEST.pattern})\s+```",
        header,
    )
    if match is None:
        raise BaseImageError(f"no official Debian index digest in {OFFICIAL_METADATA}")
    return match[1]


def _resolve(run: Run, source: str) -> tuple[str, str]:
    """Return the newest digest of TAG, and the registry to copy it from.

    Only AWS has fallbacks: Google, then the Docker Official Images metadata with Vultr.
    """
    options: tuple[str, ...] = ("--retry-times", "3", "--no-tags", "--format", "{{.Digest}}")
    lookups: tuple[str, ...] = (AWS_DEBIAN, GOOGLE_DEBIAN) if source == AWS_DEBIAN else (source,)
    registry: str
    for registry in lookups:
        tag: str = f"docker://{registry}:{TAG}"
        if registry != source:
            print(f"falling back to {tag} for the digest lookup", flush=True)
        answer: subprocess.CompletedProcess[str] = _skopeo(run, "inspect", *options, tag)
        if answer.returncode != 0 and source == AWS_DEBIAN:
            print(f"could not look up {tag}: {answer.stderr.strip()}", flush=True)
            continue
        digest: str = _checked(answer, f"look up {tag}")
        if not DIGEST.fullmatch(digest):
            raise BaseImageError(f"{tag}: {digest!r} is not a digest")
        print(f"resolved {tag} to {digest}", flush=True)
        return registry, digest

    # Only AWS gets here: any other source has returned or raised.
    print(f"falling back to Docker Official Images metadata: {OFFICIAL_METADATA}", flush=True)
    official: str = _official_digest()
    print(f"resolved Debian {TAG} to {official} for download from {VULTR_DEBIAN}", flush=True)
    return VULTR_DEBIAN, official


def _copy(run: Run, source: str, digest: str, destination: str) -> None:
    # Copy the entire multi-platform image. The tag keeps GHCR from treating it as untagged.
    target: str = f"docker://{destination.partition('@')[0]}:{digest.removeprefix('sha256:')[:16]}"
    options: tuple[str, ...] = ("--all", "--preserve-digests", "--retry-times", "3")
    sources: tuple[str, ...] = (
        DEBIAN_SOURCES[DEBIAN_SOURCES.index(source) :] if source in DEBIAN_SOURCES else (source,)
    )
    failures: list[str] = []
    registry: str
    for registry in sources:
        image: str = f"docker://{registry}@{digest}"
        if failures:
            print(f"falling back to {image} for the image copy", flush=True)
        done: subprocess.CompletedProcess[str] = _skopeo(run, "copy", *options, image, target)
        if done.returncode == 0:
            print(f"copied {image} to {destination}", flush=True)
            return
        failure: str = f"could not copy {image}: {done.stderr.strip()}"
        print(failure, flush=True)
        failures.append(failure)

    raise BaseImageError("\n".join(failures))


def update(path: Path, run: Run) -> bool:
    """Pin the newest base image in toolchains.toml. Return False if it is pinned already.

    The image is copied to our registry first, also when only the copy is missing. If anything
    ultimately fails, the file stays as it is.
    """
    pinned: str = load_toolchain(path).base_image
    name: str
    old: str
    _: str
    name, _, old = pinned.partition("@")
    source: str
    new: str
    source, new = _resolve(run, name)

    image: str = f"{name}@{new}"
    copy: str = copy_of(image)
    if _skopeo(run, "inspect", "--raw", f"docker://{copy}").returncode == 0:
        print(f"already available at {copy}", flush=True)
    else:
        _copy(run, source, new, copy)

    if new == old:
        return False
    text: str = path.read_text(encoding="utf-8")
    path.write_text(text.replace(pinned, image), encoding="utf-8")
    return True
