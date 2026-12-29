"""Runs docker or podman. No other module calls them."""

import os
import shutil
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path

NAMES: tuple[str, ...] = ("docker", "podman")

# How the engines and GHCR say that an image is not there. GHCR refuses access to a package that
# does not exist, so as not to reveal whether it is private.
ABSENT: tuple[str, ...] = (
    "manifest unknown",
    "name unknown",
    "not found",
    "denied",
    "unauthorized",
    "forbidden",
)

TAIL_LINES: int = 40

# Limit for a container that runs the image. The tests run four at a time.
MEMORY: str = "2g"


class EngineError(RuntimeError):
    """The container tool failed, or is not the one that was asked for."""


def default_engine() -> str:
    return os.environ.get("OCS_ENGINE") or ("podman" if shutil.which("podman") else "docker")


class ContainerEngine:
    def __init__(
        self, name: str, run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run
    ) -> None:
        if name not in NAMES:
            raise EngineError(f"unknown engine {name!r}, use one of: {', '.join(NAMES)}")
        self.name: str = name
        self._subprocess_run: Callable[..., subprocess.CompletedProcess[str]] = run

    def _try(
        self, *arguments: str, stderr: int = subprocess.PIPE
    ) -> subprocess.CompletedProcess[str]:
        try:
            return self._subprocess_run(
                [self.name, *arguments],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=stderr,
                encoding="utf-8",
                errors="replace",
            )
        except FileNotFoundError as error:
            raise EngineError(f"{self.name} is not installed") from error

    def _run(self, *arguments: str, stderr: int = subprocess.PIPE) -> str:
        completed_process: subprocess.CompletedProcess[str] = self._try(*arguments, stderr=stderr)
        if completed_process.returncode != 0:
            output: list[str] = (
                (completed_process.stdout or "") + (completed_process.stderr or "")
            ).splitlines()
            tail: str = "\n".join(output[-TAIL_LINES:])
            raise EngineError(
                f"{self.name} {arguments[0]} failed with exit code "
                f"{completed_process.returncode}:\n{tail}"
            )
        return completed_process.stdout

    def verify(self) -> None:
        """Check that the engine answers, and that `docker` is not Podman under another name."""
        if self.name == "podman":
            self._run("version")
            return
        template: str = "{{range .Server.Components}}{{.Name}};{{end}}"
        server: str = self._run("version", "--format", template)
        if "podman" in server.lower():
            raise EngineError(
                "the docker command is connected to Podman, probably through DOCKER_HOST. "
                "Use --engine podman, or point DOCKER_HOST at a Docker daemon"
            )

    def build(
        self,
        context: Path,
        tag: str,
        *,
        target: str | None = None,
        build_args: Mapping[str, str] | None = None,
        no_cache: bool = False,
    ) -> None:
        arguments: list[str] = [
            "build",
            "--network",
            "none",
            "-f",
            str(context / "Containerfile"),
            "-t",
            tag,
        ]
        if self.name == "docker":
            arguments.append("--load")  # the docker-container driver keeps the image otherwise
        if no_cache:
            arguments.append("--no-cache")
        if target:
            arguments += ["--target", target]
        key: str
        value: str
        for key, value in (build_args or {}).items():
            arguments += ["--build-arg", f"{key}={value}"]
        self._run(*arguments, str(context), stderr=subprocess.STDOUT)

    def exists(self, tag: str) -> bool:
        return self._try("image", "inspect", tag).returncode == 0

    def pull(self, tag: str) -> bool:
        """Return False if the registry does not have the image, and raise if it cannot tell."""
        completed_process: subprocess.CompletedProcess[str] = self._try("pull", tag)
        if completed_process.returncode == 0:
            return True
        if any(word in completed_process.stderr.lower() for word in ABSENT):
            return False
        raise EngineError(f"could not pull {tag}: {completed_process.stderr.strip()}")

    def push(self, tag: str) -> None:
        self._run("push", tag)

    def export(self, tag: str, path: str, dest: Path) -> None:
        """Copy the contents of a directory in the image to dest."""
        dest.mkdir(parents=True, exist_ok=True)
        # An image made from scratch has no command, and create insists on one. It never runs.
        container: str = self._run("create", "--pull", "never", tag, "none").strip()
        try:
            self._run("cp", f"{container}:{path}/.", str(dest))
        finally:
            self._run("rm", container)

    def run_command(
        self,
        tag: str,
        *,
        mounts: Mapping[Path, str] | None = None,
        env: Mapping[str, str] | None = None,
        entrypoint: str | None = None,
        user: str | None = None,
    ) -> list[str]:
        """Return the command that runs the image as a restricted Kubernetes pod would."""
        command: list[str] = [self.name, "run", "--rm", "--network", "none", "--read-only"]
        command += ["--tmpfs", "/tmp", "--cap-drop", "ALL"]
        command += ["--security-opt", "no-new-privileges"]
        # An endless loop in MiniZinc once used up all memory of the test machine. The second limit
        # is for memory and swap together, so there is no swap.
        command += ["--memory", MEMORY, "--memory-swap", MEMORY]
        # Never look for a missing local image on Docker Hub.
        command += ["--pull", "never"]
        source: Path
        destination: str
        for source, destination in (mounts or {}).items():
            command += ["-v", f"{source}:{destination}:ro"]
        key: str
        value: str
        for key, value in (env or {}).items():
            command += ["-e", f"{key}={value}"]
        if entrypoint:
            command += ["--entrypoint", entrypoint]
        if user:
            command += ["--user", user]
        return [*command, tag]
