"""Runs MiniZinc in an image or in an unpacked tree, and parses its output."""

import json
import os
import subprocess
import tempfile
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple, cast

from ocs.internal.engine import ContainerEngine

# Seconds until a run that ignores every limit is killed. Longer than the longest limit of a test.
DEADLINE: float = 200

# Per-process limit for runs outside a container.
# This counts reserved addresses too, so it is larger than the limit for containers.
ADDRESS_SPACE_KB: int = 4_000_000

# Runs minizinc and reports its exit code, how many of its processes are left a second after it
# ended, and when it started and ended. The same script runs in containers and on the host, so
# leftover processes are counted in the same way everywhere. They are recognised by a variable
# they inherit, and killed: they would hold the output open, and use up the test machine.
# A process gets the variable only from its parent, so if none is left, none can follow. Then there
# is no need to wait the whole second. It takes two counts, in case one missed a process that had
# just started another one and ended.
PROBE: str = r"""
[ -n "$OCS_ADDRESS_SPACE_KB" ] && ulimit -v "$OCS_ADDRESS_SPACE_KB"
start=$(date +%s.%N)
env OCS_MARK="$OCS_ID" "${OCS_MINIZINC:-minizinc}" "$@" & p=$!
( trap 'kill "$s"; exit' TERM; sleep "$OCS_DEADLINE" & s=$!; wait "$s"; kill -KILL "$p" ) \
  >/dev/null 2>&1 & watchdog=$!
[ -n "$OCS_TERM_AFTER" ] && { sleep "$OCS_TERM_AFTER"; kill -TERM "$p"; }
wait "$p"; code=$?
end=$(date +%s.%N)
kill "$watchdog"
tries=0; empty=0
while files=$(grep -lzx "OCS_MARK=$OCS_ID" /proc/[0-9]*/environ 2>/dev/null)
  if [ -z "$files" ]; then empty=$((empty+1)); else empty=0; fi
  [ "$empty" -lt 2 ] && [ "$tries" -lt 10 ]
do sleep 0.1; tries=$((tries+1)); done
n=0
for file in $files; do
  pid=${file#/proc/}; n=$((n+1)); kill -KILL "${pid%/environ}"
done
printf '\nocs-probe %s %s %s %s\n' "$code" "$n" "$start" "$end" >&2
"""


class ParsedOutput(NamedTuple):
    """What MiniZinc wrote to its standard output."""

    solutions: list[dict[str, object]]
    status: str | None
    errors: list[str]
    bad_lines: list[str]


@dataclass(frozen=True)
class Result:
    exit_code: int
    solutions: list[dict[str, object]]
    status: str | None
    errors: list[str]
    bad_lines: list[str]
    seconds: float
    leftover: int


def decode_minizinc_value(value: object) -> object:
    """Turn MiniZinc's {"set": [[4, 5], 7]} into {4, 5, 7}, at any depth."""
    if isinstance(value, list):
        return [decode_minizinc_value(item) for item in value]
    if not isinstance(value, dict):
        return value
    if value.keys() != {"set"}:
        return {key: decode_minizinc_value(item) for key, item in value.items()}
    members: set[int] = set()
    item: int | list[int]
    low: int
    high: int
    for item in value["set"]:
        if isinstance(item, list):
            low, high = item  # a range: anything but a pair raises ValueError
            members.update(range(low, high + 1))
        else:
            members.add(item)
    return members


def parse_minizinc_output(stdout: str) -> ParsedOutput:
    """Return the solutions, the status, the errors, and the lines that should not be there."""
    solutions: list[dict[str, object]] = []
    status: str | None = None
    errors: list[str] = []
    bad_lines: list[str] = []
    line: str
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            message: dict[str, object] = json.loads(line)
            kind: object = message["type"]
            if kind == "solution":
                output: dict[str, object] = cast(dict[str, object], message["output"])
                solution: object = decode_minizinc_value(output["json"])
                solutions.append(cast(dict[str, object], solution))
            elif kind == "status":
                status = cast(str, message["status"])
            elif kind == "error":
                errors.append(f"{message['what']}: {message.get('message', '')}")
        except (ValueError, KeyError, TypeError):
            bad_lines.append(line)
    return ParsedOutput(solutions, status, errors, bad_lines)


def _probe_environment(term_after: float | None) -> dict[str, str]:
    return {
        "OCS_ID": uuid.uuid4().hex,
        "OCS_DEADLINE": str(DEADLINE),
        "OCS_TERM_AFTER": "" if term_after is None else str(term_after),
    }


def _build_solver_arguments(solver: str, args: tuple[str, ...], *files: str) -> list[str]:
    options: list[str] = ["--solver", solver, "--json-stream", "--output-mode", "json"]
    return ["-c", PROBE, "sh", *options, *args, *files]


def _run(command: list[str], env: Mapping[str, str] | None = None) -> Result:
    done: subprocess.CompletedProcess[str] = subprocess.run(
        command, env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8"
    )
    reports: list[str] = [
        line for line in done.stderr.splitlines() if line.startswith("ocs-probe ")
    ]
    if not reports:
        raise RuntimeError(f"the probe did not report, exit code {done.returncode}: {done.stderr}")
    code: str
    leftover: str
    start: str
    end: str
    code, leftover, start, end = reports[-1].split()[1:]  # the first word is "ocs-probe"
    output: ParsedOutput = parse_minizinc_output(done.stdout)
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
        return _run([*command, *_build_solver_arguments(solver, args, *files)])


class TreeTarget:
    """MiniZinc in a directory on this machine, shielded from the user's own configuration."""

    def __init__(self, minizinc: Path, models: Path) -> None:
        self.minizinc: Path = minizinc
        self.models: Path = models

    def solve(
        self,
        solver: str,
        model: str,
        *args: str,
        data: str | None = None,
        term_after: float | None = None,
    ) -> Result:
        hidden: tuple[str, ...] = ("MZN_SOLVER_PATH", "LD_LIBRARY_PATH")
        env: dict[str, str] = {key: value for key, value in os.environ.items() if key not in hidden}
        env |= _probe_environment(term_after)
        env["OCS_MINIZINC"] = str(self.minizinc)
        env["OCS_ADDRESS_SPACE_KB"] = str(ADDRESS_SPACE_KB)
        files: list[str] = [str(self.models / name) for name in (model, data) if name]
        home: str
        with tempfile.TemporaryDirectory(prefix="ocs-home-") as home:
            env["HOME"] = home
            return _run(["sh", *_build_solver_arguments(solver, args, *files)], env)
