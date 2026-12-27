"""Chooses what to test: an image on Docker or Podman, or the archive unpacked on this machine."""

import tarfile
from pathlib import Path

import pytest
import reference

from ocs.assemble import NAME, archive_path
from ocs.build import load_project
from ocs.engine import Engine, default_engine
from ocs.runner import ContainerTarget, Result, TreeTarget

ROOT: Path = Path(__file__).parents[2]
MODELS: Path = ROOT / "tests" / "models"

# Free search may change the order of the solutions, but not their number.
fixed_or_free_search: pytest.MarkDecorator = pytest.mark.parametrize(
    "args", [(), ("-f",)], ids=["fixed", "free"]
)


def declares(component, capability: str) -> bool:
    return capability in component.solver.capabilities


def pytest_addoption(parser):
    group: pytest.OptionGroup = parser.getgroup("ocs")
    group.addoption("--target", choices=("docker", "podman", "archive"), default=default_engine())
    group.addoption("--archive-engine", default=default_engine(), help="engine that built it")
    group.addoption("--solver", help="test this component only")
    group.addoption("--package-version", default="dev")


def pytest_generate_tests(metafunc):
    if "component" not in metafunc.fixturenames:
        return
    components: dict = load_project(ROOT).components
    names: list[str] = [name for name, component in components.items() if component.solver]
    wanted: str | None = metafunc.config.getoption("--solver")
    if wanted:
        if wanted not in names:
            raise pytest.UsageError(f"--solver {wanted}: choose from {', '.join(names)}")
        names = [wanted]
    if "instance" in metafunc.fixturenames:
        # A model using a solver's own include file runs only with that solver.
        cases: list = []
        instance: str
        name: str
        for instance in reference.CASES:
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
    name: str = pytestconfig.getoption("--target")
    if name == "archive":
        return None
    engine: Engine = Engine(name)
    engine.verify()
    return engine


@pytest.fixture(scope="session")
def unpacked(pytestconfig, project, version, tmp_path_factory):
    """The archive, unpacked to a new directory with a space in its name."""
    target: str = pytestconfig.getoption("--target")
    built_by: str = pytestconfig.getoption("--archive-engine") if target == "archive" else target
    archive: Path = archive_path(project, built_by, version)
    directory: Path = tmp_path_factory.mktemp("open constraint")
    tar: tarfile.TarFile
    with tarfile.open(archive) as tar:
        tar.extractall(directory, filter="data")
    tree: Path
    (tree,) = directory.iterdir()
    return tree


@pytest.fixture(scope="session")
def tree(engine, unpacked, version, tmp_path_factory):
    """The files that the target runs: those in the runtime image, or the unpacked archive."""
    if engine is None:
        return unpacked
    directory: Path = tmp_path_factory.mktemp("image")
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
        result: Result = make_target().solve(component.solver.id, model, *args, **options)
        assert result.bad_lines == []
        assert result.leftover == 0
        return result

    return run


@pytest.fixture
def only_solver(pytestconfig, project):
    """For a test of one solver: its ID, or a skip if another solver was chosen."""

    def choose(name: str) -> str:
        if pytestconfig.getoption("--solver") not in (None, name):
            pytest.skip("another solver was chosen")
        return project.components[name].solver.id

    return choose
