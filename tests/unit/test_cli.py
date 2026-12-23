import subprocess

import pytest
from support import FakeEngine

from ocs.cli import main
from ocs.engine import EngineError


@pytest.fixture
def pytest_runs(root, monkeypatch):
    """Records the test runs that `ocs test` starts, which end with exit code 5."""
    commands = []

    def run(command, **options):
        assert options["cwd"] == root
        commands.append(command)
        return subprocess.CompletedProcess(command, 5)

    monkeypatch.setattr("ocs.cli.subprocess.run", run)
    return commands


def option(command: list[str], name: str) -> str | None:
    return command[command.index(name) + 1] if name in command else None


def add_archive(root, engine: str) -> None:
    path = root / ".ocs/dist" / engine / "minizinc-solvers-dev-linux-x86_64.tar.gz"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")


def test_test_runs_the_conformance_tests_and_returns_their_result(root, pytest_runs, monkeypatch):
    monkeypatch.setattr("ocs.cli.Engine", lambda name: FakeEngine(local=["minizinc-solvers"]))
    add_archive(root, "docker")
    assert main(["test", "--target", "docker", "--solver", "gecode"]) == 5
    (command,) = pytest_runs
    assert "tests/conformance" in command
    assert option(command, "--target") == "docker"
    assert option(command, "--solver") == "gecode"
    assert option(command, "--package-version") == "dev"
    assert option(command, "--dist") == "loadgroup"  # keeps the timing tests on one worker


def test_test_can_use_the_archive_of_either_engine(root, pytest_runs):
    add_archive(root, "docker")
    assert main(["test", "--target", "archive", "--engine", "docker"]) == 5
    assert option(pytest_runs[0], "--target") == "archive"
    assert option(pytest_runs[0], "--archive-engine") == "docker"


@pytest.mark.parametrize("target", ["archive", "podman"])
def test_test_needs_something_to_test(root, pytest_runs, monkeypatch, capsys, target):
    monkeypatch.setattr("ocs.cli.Engine", lambda name: FakeEngine())
    assert main(["test", "--target", target, "--engine", "podman"]) == 1
    assert "ocs assemble --engine podman" in capsys.readouterr().err
    assert pytest_runs == []


def test_test_stops_when_docker_is_podman(root, pytest_runs, monkeypatch, capsys):
    class Disguised(FakeEngine):
        def verify(self):
            raise EngineError("the docker command is connected to Podman")

    monkeypatch.setattr("ocs.cli.Engine", lambda name: Disguised())
    assert main(["test", "--target", "docker"]) == 1
    assert "connected to Podman" in capsys.readouterr().err
    assert pytest_runs == []
