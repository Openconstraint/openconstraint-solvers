import os
import shlex
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import NoReturn

import pytest
from support import FakeContainerEngine, write_script

from ocs.cli import main
from ocs.internal.engine import ContainerEngine, EngineError
from ocs.internal.project import Project

REPO_ROOT: Path = Path(__file__).parents[2]
JUSTFILE: Path = REPO_ROOT / "justfile"

needs_just: pytest.MarkDecorator = pytest.mark.skipif(
    shutil.which("just") is None, reason="just is not installed"
)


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
    """Record pytest commands without starting another test run."""
    commands: list[list[str]] = []

    def run(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        assert options["cwd"] == root
        commands.append(command)
        return subprocess.CompletedProcess(command, 5)

    monkeypatch.setattr(subprocess, "run", run)
    return commands


def test_licenses_lists_all_components_without_running_tests(
    root: Path, pytest_runs: list[list[str]], capsys: pytest.CaptureFixture[str]
) -> None:
    # Checking licences needs no image keys, so it must not read the recipes.
    (root / "components/alpha/Containerfile").unlink()

    assert main(["licenses"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "alpha 1.2.3: MIT",
        "cbc 1.2.3: MIT",
        "minizinc 1.2.3: MIT",
    ]
    assert pytest_runs == []


def test_licenses_reports_a_missing_licence_file(
    root: Path, pytest_runs: list[list[str]], capsys: pytest.CaptureFixture[str]
) -> None:
    lock: Path = root / "components/cbc/sources.lock.toml"
    lock.write_text(lock.read_text().replace("LICENSE", "MISSING"))
    assert main(["licenses"]) == 1
    assert "cbc: licence file MISSING" in capsys.readouterr().err
    assert pytest_runs == []


def option(command: list[str], name: str) -> str | None:
    return command[command.index(name) + 1] if name in command else None


def add_archive(root: Path, engine: str) -> None:
    path: Path = root / ".ocs/dist" / engine / "minizinc-solvers-dev-linux-x86_64.tar.gz"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")


def forbid_assemble(
    project: Project, engine: ContainerEngine, version: str, *, build_missing: bool = True
) -> NoReturn:
    raise AssertionError(f"assemble({engine.name!r}, {version!r}) must not be called")


@pytest.fixture
def nothing_starts(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail if `ocs test` creates a container engine or assembles."""

    def forbid_engine(name: str) -> NoReturn:
        raise AssertionError(f"engine {name!r} must not be instantiated")

    monkeypatch.setattr("ocs.test.ContainerEngine", forbid_engine)
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)


@pytest.mark.parametrize("engine_name", ["docker", "podman"])
@pytest.mark.parametrize(
    ("options", "target"),
    [
        ((), "image"),
        (("--target", "image"), "image"),
        (("--target", "archive"), "archive"),
    ],
    ids=["default", "image", "archive"],
)
def test_test_assembles_then_runs_conformance_tests(
    root: Path,
    pytest_runs: list[list[str]],
    monkeypatch: pytest.MonkeyPatch,
    engine_name: str,
    options: tuple[str, ...],
    target: str,
) -> None:
    engines: list[ExactTagEngine] = []
    assemblies: list[tuple[str, str]] = []

    def make_engine(name: str) -> ExactTagEngine:
        engines.append(ExactTagEngine(name=name))
        return engines[-1]

    def fake_assemble(project: Project, engine: ContainerEngine, version: str) -> Path:
        assemblies.append((engine.name, version))
        return project.root / ".ocs/dist" / engine.name

    monkeypatch.setattr("ocs.test.ContainerEngine", make_engine)
    monkeypatch.setattr("ocs.test.assemble", fake_assemble)

    assert main(["test", "alpha", "--engine", engine_name, *options]) == 5
    assert [(engine.name, engine.verified) for engine in engines] == [(engine_name, 1)]
    assert assemblies == [(engine_name, "dev")]
    command: list[str]
    (command,) = pytest_runs
    assert "tests/conformance" in command
    assert option(command, "--target") == target
    assert option(command, "--engine") == engine_name
    assert option(command, "--solver") == "alpha"
    assert option(command, "--package-version") == "dev"
    assert option(command, "--dist") == "loadgroup"  # keeps the timing tests on one worker


def test_test_no_assemble_uses_prepared_package(
    root: Path, pytest_runs: list[list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: ExactTagEngine = ExactTagEngine(
        name="docker", local={"minizinc-solvers:dev", "minizinc-solvers:dev-dist"}
    )
    monkeypatch.setattr("ocs.test.ContainerEngine", lambda name: engine)
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)
    add_archive(root, "docker")

    assert main(["test", "alpha", "--no-assemble", "--engine", "docker"]) == 5
    assert engine.verified == 1
    command: list[str]
    (command,) = pytest_runs
    assert option(command, "--target") == "image"
    assert option(command, "--engine") == "docker"
    assert option(command, "--solver") == "alpha"


@pytest.mark.usefixtures("nothing_starts")
def test_test_no_assemble_archive_needs_no_container_engine(
    root: Path, pytest_runs: list[list[str]]
) -> None:
    add_archive(root, "docker")

    assert main(["test", "--no-assemble", "--target", "archive", "--engine", "docker"]) == 5
    assert option(pytest_runs[0], "--target") == "archive"
    assert option(pytest_runs[0], "--engine") == "docker"
    assert option(pytest_runs[0], "--solver") is None


@pytest.mark.parametrize(
    ("target", "with_archive", "local_tags"),
    [
        ("archive", False, ()),
        ("image", False, ("minizinc-solvers:dev", "minizinc-solvers:dev-dist")),
        ("image", True, ()),
        ("image", True, ("minizinc-solvers:dev",)),
        ("image", True, ("minizinc-solvers:dev-dist",)),
    ],
    ids=[
        "archive-missing",
        "image-missing-archive",
        "image-missing-images",
        "image-missing-dist-image",
        "image-missing-runtime-image",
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
        "ocs.test.ContainerEngine", lambda name: ExactTagEngine(name=name, local=local_tags)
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

    monkeypatch.setattr("ocs.test.ContainerEngine", lambda name: Disguised())
    monkeypatch.setattr("ocs.test.assemble", forbid_assemble)

    assert main(["test", "--engine", "docker", *extra]) == 1
    assert "connected to Podman" in capsys.readouterr().err
    assert pytest_runs == []


@pytest.mark.usefixtures("nothing_starts")
@pytest.mark.parametrize(
    ("solver", "argv"),
    [
        ("invalid", ("invalid",)),
        ("minizinc", ("--engine", "podman", "minizinc")),
        ("invalid", ("--no-assemble", "--target", "image", "invalid")),
        ("minizinc", ("minizinc", "--no-assemble", "--target", "archive")),
    ],
)
def test_invalid_solver_fails_before_engine_or_assembly(
    root: Path,
    pytest_runs: list[list[str]],
    capsys: pytest.CaptureFixture[str],
    solver: str,
    argv: tuple[str, ...],
) -> None:
    assert main(["test", *argv]) == 1
    error: str = capsys.readouterr().err
    assert solver in error
    assert "alpha, cbc" in error
    assert pytest_runs == []


@pytest.mark.usefixtures("nothing_starts")
def test_old_solver_flag_is_rejected(root: Path, pytest_runs: list[list[str]]) -> None:
    error: pytest.ExceptionInfo[SystemExit]
    with pytest.raises(SystemExit) as error:
        main(["test", "--solver", "alpha"])
    assert error.value.code == 2
    assert pytest_runs == []


@pytest.mark.usefixtures("nothing_starts")
@pytest.mark.parametrize("engine", ["docker", "podman"])
def test_target_does_not_name_an_engine(
    root: Path, pytest_runs: list[list[str]], engine: str
) -> None:
    error: pytest.ExceptionInfo[SystemExit]
    with pytest.raises(SystemExit) as error:
        main(["test", "--target", engine])
    assert error.value.code == 2
    assert pytest_runs == []


@pytest.mark.usefixtures("nothing_starts")
def test_invalid_version_fails_before_engine_or_assembly(
    root: Path, pytest_runs: list[list[str]], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["test", "--version", "1.0 beta"]) == 1
    assert "1.0 beta" in capsys.readouterr().err
    assert pytest_runs == []


@pytest.mark.usefixtures("nothing_starts")
@pytest.mark.parametrize(
    "argv",
    [
        ("--engine", "podman", "--engine", "podman"),
        ("--engine", "docker", "--eng=podman"),
        ("--target", "image", "--target", "archive"),
    ],
)
def test_repeated_engine_or_target_is_rejected(
    root: Path,
    pytest_runs: list[list[str]],
    capsys: pytest.CaptureFixture[str],
    argv: tuple[str, ...],
) -> None:
    error: pytest.ExceptionInfo[SystemExit]
    with pytest.raises(SystemExit) as error:
        main(["test", *argv])
    assert error.value.code == 2
    assert "may be given only once" in capsys.readouterr().err
    assert pytest_runs == []


def run_just(tmp_path: Path, uv: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Run a recipe of the repository's justfile, with a shell script in place of uv."""
    bin_dir: Path = tmp_path / "bin"
    write_script(bin_dir / "uv", uv)
    env: dict[str, str] = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
    env.pop("DOCKER_HOST", None)  # a recipe that needs it has to set it itself
    command: list[str] = ["just", "--justfile", str(JUSTFILE)]
    command += ["--working-directory", str(REPO_ROOT), *arguments]
    return subprocess.run(command, env=env, capture_output=True, text=True)


@needs_just
def test_just_test_all_assembles_once_before_the_tests_that_need_it(tmp_path: Path) -> None:
    log: Path = tmp_path / "uv.log"
    # assemble takes a moment here, so a test that did not wait for it would be logged first.
    uv: str = (
        'case "$*" in *" assemble "*) sleep 0.2 ;; esac\n'
        f'printf "%s|%s\\n" "$DOCKER_HOST" "$*" >> {shlex.quote(str(log))}\n'
    )

    completed: subprocess.CompletedProcess[str] = run_just(tmp_path, uv, "test-all")

    assert completed.returncode == 0, completed.stderr
    calls: list[str] = log.read_text(encoding="utf-8").splitlines()
    assemble: str = "|run ocs assemble --engine podman"
    podman: str = "|run ocs test --engine podman --no-assemble"
    archive: str = "|run ocs test --engine podman --target archive --no-assemble"
    docker: str = "unix:///var/run/docker.sock|run ocs test --engine docker --target image"
    assert sorted(calls) == sorted([assemble, podman, archive, docker])
    assert calls.index(assemble) < min(calls.index(podman), calls.index(archive))
    # The calls do not show whether the three test runs happen at the same time.
    assert "[parallel]\ntest-all:" in JUSTFILE.read_text(encoding="utf-8")


@needs_just
@pytest.mark.parametrize(
    ("recipe", "options", "solver"),
    [
        ("test", "--engine podman --target image", "invalid"),
        ("test", "--engine podman --target image", "invalid solver"),
        ("test", "--engine podman --target image", "minizinc"),
        ("test-docker", "--engine docker --target image", "invalid solver"),
        ("test-archive", "--engine podman --target archive", "invalid solver"),
    ],
)
def test_just_invalid_solver_fails_before_engine_or_assembly(
    tmp_path: Path, recipe: str, options: str, solver: str
) -> None:
    completed: subprocess.CompletedProcess[str] = run_just_with_ocs(tmp_path, recipe, solver)

    assert completed.returncode == 1
    assert solver in completed.stderr
    assert "gecode" in completed.stderr
    uv_calls: list[str] = (tmp_path / "uv.log").read_text(encoding="utf-8").splitlines()
    assert uv_calls == [f"run ocs test {options} {solver}"]
    assert not (tmp_path / "engine.log").exists()


@needs_just
@pytest.mark.parametrize(
    ("recipe", "arguments"),
    [
        ("test", ("--engine", "docker")),
        ("test", ("--target", "archive")),
        ("test-docker", ("--target", "archive")),
        ("test-docker", ("--engine", "podman")),
        ("test-archive", ("--target", "image")),
        ("test-archive", ("--engine=docker",)),
    ],
)
def test_just_recipe_refuses_another_engine_or_target(
    tmp_path: Path, recipe: str, arguments: tuple[str, ...]
) -> None:
    completed: subprocess.CompletedProcess[str] = run_just_with_ocs(tmp_path, recipe, *arguments)

    assert completed.returncode != 0
    assert "may be given only once" in completed.stderr
    assert not (tmp_path / "engine.log").exists()


def run_just_with_ocs(tmp_path: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Run a recipe with the real `ocs`, logging its calls and any container tool's."""
    uv_log: Path = tmp_path / "uv.log"
    engine_log: Path = tmp_path / "engine.log"
    tool: str
    for tool in ("docker", "podman", "skopeo"):
        log_call: str = f'echo "{tool} $*" >> {shlex.quote(str(engine_log))}\nexit 99\n'
        write_script(tmp_path / "bin" / tool, log_call)
    # Run `uv run ocs ...` with the active interpreter, so that this stays offline and fast.
    program: str = "import sys; from ocs.cli import main; sys.exit(main(sys.argv[1:]))"
    uv: str = (
        f'printf "%s\\n" "$*" >> {shlex.quote(str(uv_log))}\n'
        '[ "$1 $2" = "run ocs" ] || exit 98\n'
        "shift 2\n"
        f'exec {shlex.quote(sys.executable)} -c {shlex.quote(program)} "$@"\n'
    )

    return run_just(tmp_path, uv, *arguments)
