import os
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import NoReturn

import pytest
from support import FakeContainerEngine

from ocs.cli import main
from ocs.internal.engine import ContainerEngine, EngineError
from ocs.internal.project import Project

REPO_ROOT: Path = Path(__file__).parents[2]
JUSTFILE: Path = REPO_ROOT / "justfile"


class ExactTagEngine(FakeContainerEngine):
    """Match exact image tags so missing runtime and -dist tags are tested separately."""

    def __init__(self, name: str = "podman", local: Iterable[str] = ()) -> None:
        super().__init__()
        self.name = name
        self.local = set(local)
        self.verified: int = 0

    def verify(self) -> None:
        self.verified += 1

    def exists(self, tag: str) -> bool:
        return tag in self.local


@pytest.fixture
def pytest_runs(root: Path, monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Records the test runs that `ocs test` starts, which end with exit code 5."""
    commands: list[list[str]] = []

    def run(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        assert options["cwd"] == root
        commands.append(command)
        return subprocess.CompletedProcess(command, 5)

    monkeypatch.setattr("ocs.cli.subprocess.run", run)
    return commands


def option(command: list[str], name: str) -> str | None:
    return command[command.index(name) + 1] if name in command else None


def add_archive(root: Path, engine: str, version: str = "dev") -> None:
    path: Path = root / ".ocs/dist" / engine / f"minizinc-solvers-{version}-linux-x86_64.tar.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")


def forbid_engine(name: str) -> NoReturn:
    raise AssertionError(f"engine {name!r} must not be instantiated")


def forbid_assemble(
    project: Project, engine: ContainerEngine, version: str, *, build_missing: bool = True
) -> NoReturn:
    raise AssertionError(f"assemble({engine.name!r}, {version!r}) must not be called")


def test_test_assembles_and_runs_conformance_tests(
    root: Path, pytest_runs: list[list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    engines: list[ExactTagEngine] = []
    assemblies: list[tuple[str, str]] = []

    def make_engine(name: str) -> ExactTagEngine:
        engine: ExactTagEngine = ExactTagEngine(name=name)
        engines.append(engine)
        return engine

    def fake_assemble(project: Project, engine: ContainerEngine, version: str) -> Path:
        assemblies.append((engine.name, version))
        add_archive(project.root, engine.name, version)
        return project.root / ".ocs/dist" / engine.name

    monkeypatch.setattr("ocs.cli.ContainerEngine", make_engine)
    monkeypatch.setattr("ocs.test.assemble", fake_assemble)

    assert main(["test", "alpha", "--target", "docker"]) == 5
    assert [engine.name for engine in engines] == ["docker"]
    assert engines[0].verified == 1
    assert assemblies == [("docker", "dev")]
    command: list[str]
    (command,) = pytest_runs
    assert "tests/conformance" in command
    assert option(command, "--target") == "docker"
    assert option(command, "--archive-engine") == "docker"
    assert option(command, "--solver") == "alpha"
    assert option(command, "--package-version") == "dev"
    assert option(command, "--dist") == "loadgroup"  # keeps the timing tests on one worker


def test_test_archive_assembles_with_the_selected_engine(
    root: Path, pytest_runs: list[list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    assemblies: list[tuple[str, str]] = []

    def fake_assemble(project: Project, engine: ContainerEngine, version: str) -> Path:
        assemblies.append((engine.name, version))
        return project.root / ".ocs/dist" / engine.name

    monkeypatch.setattr("ocs.cli.ContainerEngine", lambda name: ExactTagEngine(name=name))
    monkeypatch.setattr("ocs.test.assemble", fake_assemble)

    assert main(["test", "cbc", "--target", "archive", "--engine", "docker"]) == 5
    assert assemblies == [("docker", "dev")]
    command: list[str]
    (command,) = pytest_runs
    assert option(command, "--target") == "archive"
    assert option(command, "--archive-engine") == "docker"
    assert option(command, "--solver") == "cbc"


def test_test_no_assemble_uses_prepared_package(
    root: Path, pytest_runs: list[list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: ExactTagEngine = ExactTagEngine(
        name="docker", local={"minizinc-solvers:dev", "minizinc-solvers:dev-dist"}
    )
    monkeypatch.setattr("ocs.cli.ContainerEngine", lambda name: engine)
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)
    add_archive(root, "docker")

    assert main(["test", "alpha", "--no-assemble", "--target", "docker"]) == 5
    assert engine.verified == 1
    command: list[str]
    (command,) = pytest_runs
    assert option(command, "--target") == "docker"
    assert option(command, "--solver") == "alpha"


def test_test_no_assemble_archive_needs_no_container_engine(
    root: Path, pytest_runs: list[list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("ocs.cli.ContainerEngine", forbid_engine)
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)
    add_archive(root, "docker")

    assert main(["test", "--no-assemble", "--target", "archive", "--engine", "docker"]) == 5
    assert option(pytest_runs[0], "--target") == "archive"
    assert option(pytest_runs[0], "--archive-engine") == "docker"
    assert option(pytest_runs[0], "--solver") is None


@pytest.mark.parametrize(
    ("target", "with_archive", "local_tags"),
    [
        ("archive", False, ()),
        ("podman", False, ("minizinc-solvers:dev", "minizinc-solvers:dev-dist")),
        ("podman", True, ()),
        ("podman", True, ("minizinc-solvers:dev",)),
        ("podman", True, ("minizinc-solvers:dev-dist",)),
    ],
    ids=[
        "archive-missing",
        "podman-missing-archive",
        "podman-missing-images",
        "podman-missing-dist-image",
        "podman-missing-runtime-image",
    ],
)
def test_test_no_assemble_needs_all_prepared_artifacts(
    root: Path,
    pytest_runs: list[list[str]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    target: str,
    with_archive: bool,
    local_tags: tuple[str, ...],
) -> None:
    if with_archive:
        add_archive(root, "podman")
    monkeypatch.setattr(
        "ocs.cli.ContainerEngine", lambda name: ExactTagEngine(name=name, local=local_tags)
    )
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)

    assert main(["test", "--no-assemble", "--target", target, "--engine", "podman"]) == 1
    assert "ocs assemble --engine podman" in capsys.readouterr().err
    assert pytest_runs == []


@pytest.mark.parametrize("extra", [(), ("--no-assemble",)], ids=["assemble", "no-assemble"])
def test_test_stops_when_docker_is_podman(
    root: Path,
    pytest_runs: list[list[str]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    extra: tuple[str, ...],
) -> None:
    class Disguised(FakeContainerEngine):
        def verify(self) -> None:
            raise EngineError("the docker command is connected to Podman")

    monkeypatch.setattr("ocs.cli.ContainerEngine", lambda name: Disguised())
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)

    assert main(["test", "--target", "docker", *extra]) == 1
    assert "connected to Podman" in capsys.readouterr().err
    assert pytest_runs == []


@pytest.mark.parametrize("solver", ["invalid", "minizinc"])
@pytest.mark.parametrize(
    "argv",
    [
        ("{solver}",),
        ("--engine", "podman", "{solver}"),
        ("{solver}", "--target", "docker"),
        ("{solver}", "--target", "archive"),
        ("--no-assemble", "--target", "docker", "{solver}"),
        ("{solver}", "--no-assemble", "--target", "archive"),
    ],
)
def test_invalid_solver_fails_before_engine_or_assembly(
    root: Path,
    pytest_runs: list[list[str]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    solver: str,
    argv: tuple[str, ...],
) -> None:
    monkeypatch.setattr("ocs.cli.ContainerEngine", forbid_engine)
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)

    arguments: list[str] = ["test", *(part.format(solver=solver) for part in argv)]
    assert main(arguments) == 1
    error: str = capsys.readouterr().err
    assert solver in error
    assert "alpha, cbc" in error
    assert pytest_runs == []


def test_old_solver_flag_is_rejected(
    root: Path, pytest_runs: list[list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("ocs.cli.ContainerEngine", forbid_engine)
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)

    with pytest.raises(SystemExit) as error:
        main(["test", "--solver", "alpha"])
    assert error.value.code == 2
    assert pytest_runs == []


def test_invalid_version_fails_before_engine_or_assembly(
    root: Path,
    pytest_runs: list[list[str]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr("ocs.cli.ContainerEngine", forbid_engine)
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)

    assert main(["test", "--version", "1.0 beta"]) == 1
    assert "1.0 beta" in capsys.readouterr().err
    assert pytest_runs == []


def _parse_justfile(justfile: str) -> dict[str, tuple[list[str], list[str]]]:
    """Return recipe name -> (prerequisites, command lines) from the repository justfile."""
    recipes: dict[str, tuple[list[str], list[str]]] = {}
    current: str | None = None
    line: str
    for line in justfile.splitlines():
        if not line or line.startswith("#") or line.startswith("[") or ":=" in line:
            if not line:
                current = None
            continue
        if line.startswith((" ", "\t")):
            assert current is not None
            recipes[current][1].append(line.strip())
            continue
        match: re.Match[str] | None = re.match(r"^([A-Za-z0-9_-]+)(?:[^:]*):(.*)$", line)
        assert match is not None, line
        current = match[1]
        recipes[current] = (match[2].split(), [])
    return recipes


def test_justfile_test_recipes_delegate_directly_and_share_assembly() -> None:
    justfile: str = JUSTFILE.read_text(encoding="utf-8")
    recipes: dict[str, tuple[list[str], list[str]]] = _parse_justfile(justfile)

    # Interactive test recipes have no assembly prerequisite so OCS validates solver names first.
    recipe: str
    for recipe in ("test", "test-docker", "test-archive"):
        assert f"[positional-arguments]\n{recipe} *args:" in justfile
    assert recipes["test"] == ([], ['uv run ocs test --engine podman "$@"'])
    assert recipes["test-docker"] == (
        [],
        ['{{ docker }} uv run ocs test --engine docker "$@"'],
    )
    assert recipes["test-archive"] == (
        [],
        ['uv run ocs test --engine podman --target archive "$@"'],
    )

    # test-all shares one Podman assembly across the image and archive tests and assembles
    # once separately for real Docker.
    assert "[parallel]\ntest-all:" in justfile
    assert recipes["test-all"] == (
        ["_test-podman-prepared", "test-docker", "_test-archive-prepared"],
        [],
    )
    assert recipes["_test-podman-prepared"] == (
        ["assemble"],
        ["uv run ocs test --engine podman --no-assemble"],
    )
    assert recipes["_test-archive-prepared"] == (
        ["assemble"],
        ["uv run ocs test --engine podman --target archive --no-assemble"],
    )


@pytest.mark.skipif(shutil.which("just") is None, reason="just is not installed")
def test_just_dry_run_wiring() -> None:
    single: subprocess.CompletedProcess[str] = subprocess.run(
        ["just", "--justfile", str(JUSTFILE), "--dry-run", "test", "invalid"],
        capture_output=True,
        text=True,
        check=True,
    )
    single_lines: list[str] = [line.strip() for line in single.stderr.splitlines() if line.strip()]
    # A dry run prints the command before the shell expands positional arguments.
    assert single_lines == ['uv run ocs test --engine podman "$@"']

    all_targets: subprocess.CompletedProcess[str] = subprocess.run(
        ["just", "--justfile", str(JUSTFILE), "--dry-run", "test-all"],
        capture_output=True,
        text=True,
        check=True,
    )
    all_lines: list[str] = [
        line.strip() for line in all_targets.stderr.splitlines() if line.strip()
    ]
    assert all_lines.count("uv run ocs assemble --engine podman") == 1
    assert all_lines.count("uv run ocs test --engine podman --no-assemble") == 1
    assert all_lines.count("uv run ocs test --engine podman --target archive --no-assemble") == 1
    docker_test: str = (
        'DOCKER_HOST=unix:///var/run/docker.sock uv run ocs test --engine docker "$@"'
    )
    assert all_lines.count(docker_test) == 1
    assert len(all_lines) == 4


@pytest.mark.skipif(shutil.which("just") is None, reason="just is not installed")
@pytest.mark.parametrize(
    ("recipe", "solver"),
    [
        ("test", "invalid"),
        ("test", "invalid solver"),
        ("test", "minizinc"),
        ("test-docker", "invalid"),
        ("test-archive", "invalid"),
    ],
)
def test_just_invalid_solver_fails_before_engine_or_assembly(
    tmp_path: Path, recipe: str, solver: str
) -> None:
    bin_dir: Path = tmp_path / "bin"
    bin_dir.mkdir()
    uv_log: Path = tmp_path / "uv.log"
    engine_log: Path = tmp_path / "engine.log"

    # Forward `uv run ocs ...` directly to the active interpreter so this stays offline and fast.
    uv_script: Path = bin_dir / "uv"
    python_path: str = shlex.quote(sys.executable)
    uv_script.write_text(
        "#!/bin/sh\n"
        f'printf "%s\\n" "$*" >> {shlex.quote(str(uv_log))}\n'
        '[ "$1" = "run" ] && [ "$2" = "ocs" ] || { echo "unexpected uv call: $*" >&2; exit 98; }\n'
        "shift 2\n"
        f"exec {python_path} -c "
        '"import sys; from ocs.cli import main; sys.exit(main(sys.argv[1:]))" "$@"\n',
        encoding="utf-8",
    )
    uv_script.chmod(0o755)

    tool: str
    for tool in ("docker", "podman", "skopeo"):
        fake_tool: Path = bin_dir / tool
        fake_tool.write_text(
            "#!/bin/sh\n"
            f'printf "%s %s\\n" {tool} "$*" >> {shlex.quote(str(engine_log))}\n'
            "exit 99\n",
            encoding="utf-8",
        )
        fake_tool.chmod(0o755)

    env: dict[str, str] = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
    }
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        [
            "just",
            "--justfile",
            str(JUSTFILE),
            "--working-directory",
            str(REPO_ROOT),
            recipe,
            solver,
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 1
    assert solver in completed.stderr
    assert "gecode" in completed.stderr
    uv_calls: list[str] = uv_log.read_text(encoding="utf-8").splitlines()
    assert len(uv_calls) == 1
    assert uv_calls[0].startswith("run ocs test ")
    assert "assemble" not in uv_calls[0]
    assert not engine_log.exists()
