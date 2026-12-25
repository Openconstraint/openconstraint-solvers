"""Chooses what to test: an image on Docker or Podman, or the archive unpacked on this machine."""

import tarfile
from pathlib import Path

import pytest
import reference

from ocs.assemble import NAME, archive_path
from ocs.build import load_project
from ocs.engine import Engine, default_engine
from ocs.runner import ContainerTarget, TreeTarget

ROOT = Path(__file__).parents[2]
MODELS = ROOT / "tests" / "models"


def pytest_addoption(parser):
    group = parser.getgroup("ocs")
    group.addoption("--target", choices=("docker", "podman", "archive"), default=default_engine())
    group.addoption("--archive-engine", default=default_engine(), help="engine that built it")
    group.addoption("--solver", help="test this component only")
    group.addoption("--package-version", default="dev")


def pytest_generate_tests(metafunc):
    if "component" not in metafunc.fixturenames:
        return
    components = load_project(ROOT).components
    names = [name for name, component in components.items() if component.solver]
    wanted = metafunc.config.getoption("--solver")
    if wanted:
        if wanted not in names:
            raise pytest.UsageError(f"--solver {wanted}: choose from {', '.join(names)}")
        names = [wanted]
    if "instance" in metafunc.fixturenames:
        # A model using a solver's own include file runs only with that solver.
        cases: list = []
        for instance in reference.INSTANCES:
            prefix: str = instance.partition("_")[0]
            for name in names:
                if prefix in {"gecode", "chuffed"} and prefix != name:
                    continue
                cases.append(pytest.param(components[name], instance, id=f"{name}-{instance}"))
        metafunc.parametrize(("component", "instance"), cases)
        return
    metafunc.parametrize("component", [components[name] for name in names], ids=names)


@pytest.fixture(scope="session")
def project():
    return load_project(ROOT)


@pytest.fixture(scope="session")
def version(pytestconfig):
    return pytestconfig.getoption("--package-version")


@pytest.fixture(scope="session")
def engine(pytestconfig):
    """The verified engine of a container target, or None for the archive."""
    name = pytestconfig.getoption("--target")
    if name == "archive":
        return None
    engine = Engine(name)
    engine.verify()
    return engine


@pytest.fixture(scope="session")
def unpacked(pytestconfig, project, version, tmp_path_factory):
    """The archive, unpacked to a new directory with a space in its name."""
    target = pytestconfig.getoption("--target")
    built_by = pytestconfig.getoption("--archive-engine") if target == "archive" else target
    archive = archive_path(project, built_by, version)
    directory = tmp_path_factory.mktemp("open constraint")
    with tarfile.open(archive) as tar:
        tar.extractall(directory, filter="data")
    (tree,) = directory.iterdir()
    return tree


@pytest.fixture(scope="session")
def tree(engine, unpacked, version, tmp_path_factory):
    """The files that the target runs: those in the runtime image, or the unpacked archive."""
    if engine is None:
        return unpacked
    directory = tmp_path_factory.mktemp("image")
    engine.export(f"{NAME}:{version}", "/opt/minizinc", directory)
    return directory


@pytest.fixture(scope="session")
def make_target(engine, version, request):
    def make(user: str | None = None):
        if engine is None:
            return TreeTarget(request.getfixturevalue("unpacked") / "bin" / "minizinc", MODELS)
        return ContainerTarget(engine, f"{NAME}:{version}", MODELS, user)

    return make


@pytest.fixture
def solve(make_target, component):
    """Runs a model with the solver under test, and makes the checks that hold for every run."""

    def run(model: str, *args: str, **options):
        result = make_target().solve(component.solver.id, model, *args, **options)
        assert result.bad_lines == []
        assert result.leftover == 0
        return result

    return run
