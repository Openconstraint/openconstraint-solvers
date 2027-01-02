"""Run MiniZinc in a container or an unpacked tree with the same process monitor."""

import os
import subprocess
import tempfile
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from ocs.internal.engine import ContainerEngine
from ocs.internal.minizinc.output import ParsedOutput, parse_minizinc_output

# Seconds until a run that ignores every limit is killed. Longer than the longest limit of a test.
DEADLINE: float = 200

# Per-process limit for runs outside a container.
# This counts reserved addresses too, so it is larger than the limit for containers.
ADDRESS_SPACE_KB: int = 4_000_000

# Limit for a Java solver outside a container, for the memory that all its processes really use.
RESIDENT_KB: int = 4_000_000

PROBE: str = (resources.files("ocs.internal.minizinc") / "probe.sh").read_text(encoding="utf-8")


@dataclass(frozen=True)
class Result:
    exit_code: int
    solutions: list[dict[str, object]]
    status: str | None
    errors: list[str]
    bad_lines: list[str]
    seconds: float
    leftover: int


def _probe_environment(term_after: float | None) -> dict[str, str]:
    return {
        "OCS_ID": uuid.uuid4().hex,
        "OCS_DEADLINE": str(DEADLINE),
        "OCS_TERM_AFTER": "" if term_after is None else str(term_after),
    }


def _probe_arguments(solver: str, args: tuple[str, ...], *files: str) -> list[str]:
    options: list[str] = ["--solver", solver, "--json-stream", "--output-mode", "json"]
    return ["-c", PROBE, "sh", *options, *args, *files]


def _run(command: list[str], env: Mapping[str, str] | None = None) -> Result:
    completed_process: subprocess.CompletedProcess[bytes] = subprocess.run(
        command, env=env, stdin=subprocess.DEVNULL, capture_output=True
    )
    stderr: str = completed_process.stderr.decode(errors="backslashreplace")
    reports: list[str] = [line for line in stderr.splitlines() if line.startswith("ocs-probe ")]
    if not reports:
        raise RuntimeError(
            f"the probe did not report, exit code {completed_process.returncode}: {stderr}"
        )
    code: str
    leftover: str
    start: str
    end: str
    code, leftover, start, end = reports[-1].split()[1:]  # the first word is "ocs-probe"
    output: ParsedOutput = parse_minizinc_output(completed_process.stdout)
    return Result(
        exit_code=int(code),
        solutions=output.solutions,
        status=output.status,
        errors=output.errors,
        bad_lines=output.bad_lines,
        seconds=float(end) - float(start),
        leftover=int(leftover),
    )


class ContainerTarget:
    """MiniZinc in an image, run with the restrictions of ContainerEngine.run_command."""

    def __init__(
        self, engine: ContainerEngine, image: str, models: Path, user: str | None = None
    ) -> None:
        self.engine: ContainerEngine = engine
        self.image: str = image
        self.models: Path = models
        self.user: str | None = user

    def solve(
        self,
        solver: str,
        model: str,
        *args: str,
        data: str | None = None,
        term_after: float | None = None,
    ) -> Result:
        command: list[str] = self.engine.run_command(
            self.image,
            mounts={self.models: "/models"},
            env=_probe_environment(term_after),
            entrypoint="sh",
            user=self.user,
        )
        files: list[str] = [f"/models/{name}" for name in (model, data) if name]
        return _run([*command, *_probe_arguments(solver, args, *files)])


class TreeTarget:
    """MiniZinc in a directory on this machine, shielded from the user's own configuration."""

    def __init__(
        self, minizinc: Path, models: Path, java_solvers: frozenset[str] = frozenset()
    ) -> None:
        self.minizinc: Path = minizinc
        self.models: Path = models
        self.java_solvers: frozenset[str] = java_solvers  # by ID

    def solve(
        self,
        solver: str,
        model: str,
        *args: str,
        data: str | None = None,
        term_after: float | None = None,
    ) -> Result:
        hidden: tuple[str, ...] = (
            "MZN_SOLVER_PATH",
            "MZN_STDLIB_DIR",
            "LD_LIBRARY_PATH",
            # Any Java reads these.
            "JAVA_TOOL_OPTIONS",
            "JDK_JAVA_OPTIONS",
            "_JAVA_OPTIONS",
        )
        env: dict[str, str] = {key: value for key, value in os.environ.items() if key not in hidden}
        env |= _probe_environment(term_after)
        env["OCS_MINIZINC"] = str(self.minizinc)
        # Set both, so that neither comes from the user. Empty means no limit.
        is_java: bool = solver in self.java_solvers
        env["OCS_ADDRESS_SPACE_KB"] = "" if is_java else str(ADDRESS_SPACE_KB)
        env["OCS_RESIDENT_KB"] = str(RESIDENT_KB) if is_java else ""
        files: list[str] = [str(self.models / name) for name in (model, data) if name]
        home: str
        with tempfile.TemporaryDirectory(prefix="ocs-home-") as home:
            env["HOME"] = home
            return _run(["sh", *_probe_arguments(solver, args, *files)], env)
