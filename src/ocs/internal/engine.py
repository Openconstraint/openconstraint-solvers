"""Run Docker or Podman and inspect remote manifests without pulling them."""

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping
from pathlib import Path

NAMES: tuple[str, ...] = ("docker", "podman")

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
        self, *arguments: str, stderr: int = subprocess.PIPE, executable: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        program: str = executable or self.name
        try:
            return self._subprocess_run(
                [program, *arguments],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=stderr,
                encoding="utf-8",
                errors="replace",
            )
        except FileNotFoundError as error:
            raise EngineError(f"{program} is not installed") from error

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

    def pull_if_possible(self, tag: str) -> bool:
        """Return False if the image cannot be pulled, and warn unless the registry lacks it."""
        problem: str
        try:
            completed_process: subprocess.CompletedProcess[str] = self._try("pull", tag)
        except EngineError as error:
            problem = str(error)
        else:
            if completed_process.returncode == 0:
                return True
            message: str = (completed_process.stdout + completed_process.stderr).strip()
            if _pull_manifest_unknown(tag, message):
                return False
            problem = f"could not pull {tag}: {message}"
        # Local builds can continue without registry access.
        print(f"warning: {problem}", file=sys.stderr)
        return False

    def remote_exists(self, tag: str) -> bool:
        """Inspect the registry directly, even when the tested tag is already local."""
        result: subprocess.CompletedProcess[str] = self._try(
            "inspect", "--raw", f"docker://{tag}", executable="skopeo"
        )
        if result.returncode == 0:
            return True
        message: str = (result.stdout + result.stderr).strip()
        if _skopeo_manifest_unknown(tag, message):
            return False
        raise EngineError(
            f"cannot confirm registry status for {tag}: {message}\n"
            "Check the registry login and package read/write permissions before publishing."
        )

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


def _pull_manifest_unknown(tag: str, message: str) -> bool:
    """Ignore Docker and Podman progress and error prefixes only on a build."""
    message = message.removeprefix("Error response from daemon: ")
    message = message.removeprefix(f"manifest for {tag} not found: ")
    message = message.removeprefix(f"Trying to pull {tag}...\n")
    message = message.removeprefix("Error: ")
    message = message.removeprefix(f"unable to copy from source docker://{tag}: ")
    message = message.removeprefix(f"initializing source docker://{tag}: ")
    return _manifest_unknown(tag, message)


def _skopeo_manifest_unknown(tag: str, message: str) -> bool:
    """Only accept an unambiguous answer about the requested manifest."""
    # Strip known wrappers only. Other errors, even alongside "manifest unknown",
    # must stop publication. Tags are case-sensitive.
    log: re.Match[str] | None = re.fullmatch(r'time="[^"]+" level=fatal msg="(.*)"', message)
    if log:
        message = log[1].replace(r"\"", '"')
    # Skopeo 1.25.2 prints "Error:" where older versions printed "Error".
    prefix: str = "Error:" if message.startswith("Error:") else "Error"
    message = message.removeprefix(f'{prefix} parsing image name "docker://{tag}": ')
    return _manifest_unknown(tag, message)


def _manifest_unknown(tag: str, message: str) -> bool:
    repository: str
    version: str
    _: str
    repository, _, version = tag.rpartition("@" if "@" in tag else ":")
    message = message.removeprefix(f"reading manifest {version} in {repository}: ")
    return message.lower() in {"manifest unknown", "manifest unknown: manifest unknown"}
