import json
import subprocess
import sys
import time
from collections.abc import Mapping
from importlib import resources
from pathlib import Path
from typing import Protocol, TypedDict, Unpack

import pytest
from support import write_script

from ocs.internal.engine import ContainerEngine
from ocs.internal.minizinc.output import decode_minizinc_value, parse_minizinc_output
from ocs.internal.minizinc.runner import ContainerTarget, Result, TreeTarget


class SolveOptions(TypedDict, total=False):
    data: str | None
    term_after: float | None


class FakeSolve(Protocol):
    def __call__(
        self, script: str, *, data: str | None = None, term_after: float | None = None
    ) -> Result: ...


def lines(*messages: str | Mapping[str, object]) -> bytes:
    text: str = "".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in messages)
    return text.encode()


def test_parse_minizinc_output() -> None:
    solution: dict[str, object] = {
        "type": "solution",
        "output": {"json": {"x": [1, 2]}},
        "sections": ["json"],
    }
    error: dict[str, str] = {"type": "error", "what": "syntax error", "message": "oh no"}
    output: bytes = lines(solution, {"type": "status", "status": "ALL_SOLUTIONS"}, error)
    assert parse_minizinc_output(output) == (
        [{"x": [1, 2]}],
        "ALL_SOLUTIONS",
        ["syntax error: oh no"],
        [],
    )


def test_other_messages_are_fine() -> None:
    output: bytes = lines(
        {"type": "statistics", "statistics": {}}, {"type": "warning", "message": "hm"}
    )
    assert parse_minizinc_output(output) == ([], None, [], [])


@pytest.mark.parametrize(
    "line",
    [
        "Segmentation fault",
        "[1, 2]",
        '{"x": 1}',
        '{"type": "solution"}',
        # a range in a set is a pair
        '{"type": "solution", "output": {"json": {"x": {"set": [[]]}}}}',
        '{"type": "solution", "output": {"json": {"x": {"set": [[1]]}}}}',
        '{"type": "solution", "output": {"json": {"x": {"set": [[1, 2, 3]]}}}}',
    ],
)
def test_unexpected_lines_are_kept(line: str) -> None:
    assert parse_minizinc_output(lines(line)) == ([], None, [], [line])


@pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\x85"])
def test_only_a_newline_ends_a_line(separator: str) -> None:
    # JSON allows these in a string as they are, and MiniZinc writes them so.
    line: str = f'{{"type": "error", "what": "a", "message": "b{separator}c"}}'
    assert parse_minizinc_output(lines(line)) == ([], None, [f"a: b{separator}c"], [])


@pytest.mark.parametrize(
    "value, expected",
    [
        ({"set": [[4, 5]]}, {4, 5}),
        ({"set": [1, 3]}, {1, 3}),
        ({"set": [[4, 5], 7]}, {4, 5, 7}),
        ({"set": []}, set()),
        # enum values: a name, a constructor call, and a member of an anonymous enum
        ({"set": [{"e": "A"}, {"e": "B"}]}, {'{"e": "A"}', '{"e": "B"}'}),
        (
            {"set": [{"c": "X", "e": {"e": "A"}}, {"c": "Y", "e": {"e": "A"}}]},
            {'{"c": "X", "e": {"e": "A"}}', '{"c": "Y", "e": {"e": "A"}}'},
        ),
        (
            {"set": [{"i": 1, "e": "N"}, {"e": "N", "i": 2}]},
            {'{"e": "N", "i": 1}', '{"e": "N", "i": 2}'},
        ),
        ({"s": [{"set": [1]}, {"set": [[2, 4]]}], "x": 1.5}, {"s": [{1}, {2, 3, 4}], "x": 1.5}),
    ],
)
def test_decode_minizinc_value(
    value: dict[str, object], expected: set[int] | set[str] | dict[str, object]
) -> None:
    assert decode_minizinc_value(value) == expected


def make_fake_minizinc(tmp_path: Path, script: str) -> Path:
    return write_script(tmp_path / "my programs" / "minizinc", script)


@pytest.fixture
def fake(tmp_path: Path) -> FakeSolve:
    """Runs a shell script in place of minizinc, in a directory with a space in its name."""
    models: Path = tmp_path / "models"
    models.mkdir()

    def solve(script: str, **options: Unpack[SolveOptions]) -> Result:
        program: Path = make_fake_minizinc(tmp_path, script)
        return TreeTarget(program, models).solve("org.example", "a.mzn", "-a", **options)

    return solve


@pytest.mark.parametrize(
    "line", ["bad {} byte", '{{"type": "error", "what": "a", "message": "bad {} byte"}}']
)
def test_invalid_utf8_makes_a_bad_line(fake: FakeSolve, line: str) -> None:
    result: Result = fake(f"printf '{line.format(r'\377')}\\n'")
    assert (result.errors, result.bad_lines) == ([], [line.format(r"\xff")])


def test_runner_loads_probe_outside_repository(tmp_path: Path) -> None:
    # A fresh interpreter loads the probe for the first time in tmp_path.
    subprocess.run(
        [sys.executable, "-c", "from ocs.internal.minizinc.runner import PROBE"],
        cwd=tmp_path,
        check=True,
    )


@pytest.mark.parametrize("engine", ["docker", "podman"])
def test_container_runs_the_packaged_probe_with_separate_arguments(
    engine: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    probe: str = (resources.files("ocs.internal.minizinc") / "probe.sh").read_text(encoding="utf-8")
    argument: str = 'label = "$HOME; *";'
    target: ContainerTarget = ContainerTarget(ContainerEngine(engine), "image", tmp_path)

    def capture(command: list[str], **options: object) -> subprocess.CompletedProcess[bytes]:
        assert command[0] == engine
        entrypoint: list[str] = command[command.index("--entrypoint") : command.index("-c")]
        assert entrypoint == ["--entrypoint", "sh", "image"]
        assert command[command.index("-c") :] == [
            *("-c", probe, "sh", "--solver", "org.example"),
            *("--json-stream", "--output-mode", "json", "-D", argument),
            *("/models/a model.mzn", "/models/a file.json"),
        ]
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"ocs-probe 0 0 1 2\n")

    monkeypatch.setattr(subprocess, "run", capture)
    target.solve("org.example", "a model.mzn", "-D", argument, data="a file.json")


def test_probe_preserves_arguments(tmp_path: Path) -> None:
    program: Path = make_fake_minizinc(tmp_path, """printf '%s\\n' "$@"\n""")
    models: Path = tmp_path / "my models"
    models.mkdir()
    argument: str = 'label = "$HOME; *";'
    result: Result = TreeTarget(program, models).solve(
        "org.example", "a model.mzn", "-D", argument, data="a file.json"
    )
    assert result.exit_code == 0
    assert result.bad_lines == [
        "--solver",
        "org.example",
        "--json-stream",
        "--output-mode",
        "json",
        "-D",
        argument,
        str(models / "a model.mzn"),
        str(models / "a file.json"),
    ]


def test_command_line_and_environment(
    fake: FakeSolve, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MZN_SOLVER_PATH", "/somewhere")
    monkeypatch.setenv("MZN_STDLIB_DIR", "/another/share/minizinc")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/elsewhere")
    result: Result = fake("""
        printf '%s\\n' "$@"
        echo "path=$MZN_SOLVER_PATH$MZN_STDLIB_DIR$LD_LIBRARY_PATH"
        echo "home has $(ls -A "$HOME" | wc -l) files"
    """)
    assert result.bad_lines == [
        *("--solver", "org.example", "--json-stream", "--output-mode", "json", "-a"),
        str(tmp_path / "models" / "a.mzn"),
        "path=",
        "home has 0 files",
    ]
    assert (result.exit_code, result.leftover) == (0, 0)


def test_data_file_follows_the_model(fake: FakeSolve, tmp_path: Path) -> None:
    result: Result = fake("""printf '%s\\n' "$@" | tail -2""", data="a/small.json")
    models: Path = tmp_path / "models"
    assert result.bad_lines == [str(models / "a.mzn"), str(models / "a" / "small.json")]


def test_exit_code_and_time_without_the_pause(fake: FakeSolve) -> None:
    result: Result = fake("sleep 0.3; exit 7")
    assert result.exit_code == 7
    assert 0.3 <= result.seconds < 1


def test_leftover_process_is_counted_and_killed(fake: FakeSolve) -> None:
    start: float = time.monotonic()
    # setsid: minizinc also starts solvers in a process group of their own.
    result: Result = fake("setsid sleep 30 & exit 0")
    assert result.leftover == 1
    assert time.monotonic() - start < 10


def test_process_that_ends_within_a_second_is_not_left_over(fake: FakeSolve) -> None:
    result: Result = fake("setsid sleep 0.5 & exit 0")
    assert (result.exit_code, result.leftover) == (0, 0)


def test_run_that_leaves_nothing_does_not_wait_for_it(fake: FakeSolve) -> None:
    start: float = time.monotonic()
    assert fake("exit 0").leftover == 0
    assert time.monotonic() - start < 0.8


def test_terminate(fake: FakeSolve) -> None:
    result: Result = fake("exec sleep 30", term_after=0.2)
    assert result.exit_code == 143
    assert result.seconds < 1


def test_program_that_never_ends_is_stopped(
    fake: FakeSolve, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("ocs.internal.minizinc.runner.DEADLINE", 0.5)
    result: Result = fake("setsid sleep 30 & wait")
    assert (result.exit_code, result.leftover) == (137, 1)


def test_program_that_takes_too_much_memory_is_stopped(
    fake: FakeSolve, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("ocs.internal.minizinc.runner.ADDRESS_SPACE_KB", 200_000)
    # tail keeps the whole line, because it has no end.
    result: Result = fake("head -c 400000000 /dev/zero | tail -n 1 > /dev/null")
    assert result.exit_code != 0


def run_python_as_java_solver(tmp_path: Path, code: str) -> Result:
    """Run the code in a process group of its own, as a solver of MiniZinc."""
    script: str = f"""setsid '{sys.executable}' -c '{code}' & wait $!"""
    program: Path = make_fake_minizinc(tmp_path, script)
    target: TreeTarget = TreeTarget(program, tmp_path, java_solvers=frozenset({"org.example"}))
    return target.solve("org.example", "a.mzn")


def test_java_solver_that_uses_too_much_memory_is_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("ocs.internal.minizinc.runner.RESIDENT_KB", 100_000)
    code: str = 'import time; data = b"x" * 300_000_000; time.sleep(30)'
    result: Result = run_python_as_java_solver(tmp_path, code)
    assert (result.exit_code, result.leftover) == (137, 0)
    assert result.seconds < 10


def test_java_solver_may_reserve_addresses(tmp_path: Path) -> None:
    # Java reserves far more addresses than it uses memory: 317 GB with Graal's compiler.
    flags: str = "mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS | mmap.MAP_NORESERVE"
    code: str = f"import mmap, time; data = mmap.mmap(-1, 1 << 38, {flags}); time.sleep(0.5)"
    result: Result = run_python_as_java_solver(tmp_path, code)
    assert (result.exit_code, result.leftover) == (0, 0)


def test_stderr_without_trailing_newline_does_not_hide_probe(fake: FakeSolve) -> None:
    result: Result = fake("printf 'error without newline' >&2; exit 1")
    assert result.exit_code == 1
    assert result.leftover == 0
