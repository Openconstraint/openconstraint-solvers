import json
import time

import pytest

from ocs.runner import Result, TreeTarget, decode_minizinc_value, parse_minizinc_output


def lines(*messages) -> str:
    return "".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in messages)


def test_parse_minizinc_output():
    solution = {"type": "solution", "output": {"json": {"x": [1, 2]}}, "sections": ["json"]}
    error = {"type": "error", "what": "syntax error", "message": "oh no"}
    output = lines(solution, {"type": "status", "status": "ALL_SOLUTIONS"}, error)
    assert parse_minizinc_output(output) == (
        [{"x": [1, 2]}],
        "ALL_SOLUTIONS",
        ["syntax error: oh no"],
        [],
    )


def test_other_messages_are_fine():
    output = lines({"type": "statistics", "statistics": {}}, {"type": "warning", "message": "hm"})
    assert parse_minizinc_output(output) == ([], None, [], [])


@pytest.mark.parametrize(
    "line", ["Segmentation fault", "[1, 2]", '{"x": 1}', '{"type": "solution"}']
)
def test_unexpected_lines_are_kept(line):
    assert parse_minizinc_output(lines(line)) == ([], None, [], [line])


@pytest.mark.parametrize(
    "value, expected",
    [
        ({"set": [[4, 5]]}, {4, 5}),
        ({"set": [1, 3]}, {1, 3}),
        ({"set": [[4, 5], 7]}, {4, 5, 7}),
        ({"set": []}, set()),
        ({"s": [{"set": [1]}, {"set": [[2, 4]]}], "x": 1.5}, {"s": [{1}, {2, 3, 4}], "x": 1.5}),
    ],
)
def test_decode_minizinc_value(value, expected):
    assert decode_minizinc_value(value) == expected


@pytest.fixture
def fake(tmp_path):
    """Runs a shell script in place of minizinc, in a directory with a space in its name."""
    models = tmp_path / "models"
    models.mkdir()

    def solve(script: str, **options):
        program = tmp_path / "my programs" / "minizinc"
        program.parent.mkdir(exist_ok=True)
        program.write_text("#!/bin/sh\n" + script)
        program.chmod(0o755)
        return TreeTarget(program, models).solve("org.example", "a.mzn", "-a", **options)

    return solve


def test_command_line_and_environment(fake, tmp_path, monkeypatch):
    monkeypatch.setenv("MZN_SOLVER_PATH", "/somewhere")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/elsewhere")
    result = fake("""
        printf '%s\\n' "$@"
        echo "path=$MZN_SOLVER_PATH$LD_LIBRARY_PATH"
        echo "home has $(ls -A "$HOME" | wc -l) files"
    """)
    assert result.bad_lines == [
        *("--solver", "org.example", "--json-stream", "--output-mode", "json", "-a"),
        str(tmp_path / "models" / "a.mzn"),
        "path=",
        "home has 0 files",
    ]
    assert (result.exit_code, result.leftover) == (0, 0)


def test_data_file_follows_the_model(fake, tmp_path):
    result = fake("""printf '%s\\n' "$@" | tail -2""", data="a/small.json")
    models = tmp_path / "models"
    assert result.bad_lines == [str(models / "a.mzn"), str(models / "a" / "small.json")]


def test_exit_code_and_time_without_the_pause(fake):
    result = fake("sleep 0.3; exit 7")
    assert result.exit_code == 7
    assert 0.3 <= result.seconds < 1


def test_leftover_process_is_counted_and_killed(fake):
    start = time.monotonic()
    # setsid: minizinc also starts solvers in a process group of their own.
    result = fake("setsid sleep 30 & exit 0")
    assert result.leftover == 1
    assert time.monotonic() - start < 10


def test_process_that_ends_within_a_second_is_not_left_over(fake):
    result = fake("setsid sleep 0.5 & exit 0")
    assert (result.exit_code, result.leftover) == (0, 0)


def test_run_that_leaves_nothing_does_not_wait_for_it(fake):
    start = time.monotonic()
    assert fake("exit 0").leftover == 0
    assert time.monotonic() - start < 0.8


def test_terminate(fake):
    result = fake("exec sleep 30", term_after=0.2)
    assert result.exit_code == 143
    assert result.seconds < 1


def test_program_that_never_ends_is_stopped(fake, monkeypatch):
    monkeypatch.setattr("ocs.runner.DEADLINE", 0.5)
    result = fake("setsid sleep 30 & wait")
    assert (result.exit_code, result.leftover) == (137, 1)


def test_program_that_takes_too_much_memory_is_stopped(fake, monkeypatch):
    monkeypatch.setattr("ocs.runner.ADDRESS_SPACE_KB", 200_000)
    # tail keeps the whole line, because it has no end.
    result = fake("head -c 400000000 /dev/zero | tail -n 1 > /dev/null")
    assert result.exit_code != 0


def test_stderr_without_trailing_newline_does_not_hide_probe(fake):
    result: Result = fake("printf 'error without newline' >&2; exit 1")
    assert result.exit_code == 1
    assert result.leftover == 0
