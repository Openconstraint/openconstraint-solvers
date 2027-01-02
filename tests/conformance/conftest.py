"""Chooses what to test: the image on Docker or Podman, or the archive unpacked on this machine."""

import tarfile
from collections.abc import Callable
from pathlib import Path
from typing import Protocol, TypedDict, Unpack

import brute_force
import pytest

from ocs.internal.engine import NAMES, ContainerEngine, default_engine, open_engine
from ocs.internal.manifest import Component, Solver
from ocs.internal.minizinc.runner import ContainerTarget, Result, TreeTarget
from ocs.internal.package.distribution import archive_path, runtime_image
from ocs.internal.project import Project, load_project

ROOT: Path = Path(__file__).parents[2]
MODELS: Path = ROOT / "tests" / "models"

# Free search may change the order of the solutions, but not their number.
fixed_or_free_search: pytest.MarkDecorator = pytest.mark.parametrize(
    "solver_args", [(), ("-f",)], ids=["fixed", "free"]
)


class SolveOptions(TypedDict, total=False):
    data: str | None
    term_after: float | None


class CreateTestTarget(Protocol):
    def __call__(self, user: str | None = None) -> ContainerTarget | TreeTarget: ...


class RunSolver(Protocol):
    def __call__(
        self,
        model_file: str,
        *solver_args: str,
        data: str | None = None,
        term_after: float | None = None,
    ) -> Result: ...


def tree_target(minizinc: Path) -> TreeTarget:
    """MiniZinc outside a container, with the limit that suits each solver."""
    components: dict[str, Component] = load_project(ROOT).components
    java_solvers: frozenset[str] = frozenset(
        component.solver.id
        for component in components.values()
        if component.solver and "jre" in component.needs
    )
    return TreeTarget(minizinc, MODELS, java_solvers)


def declares_capability(component: Component, capability: str) -> bool:
    assert component.solver is not None
    return capability in component.solver.capabilities


def pytest_addoption(parser: pytest.Parser) -> None:
    group: pytest.OptionGroup = parser.getgroup("ocs")
    group.addoption("--engine", choices=NAMES, default=default_engine(), help="made the package")
    group.addoption("--target", choices=("image", "archive"), default="image")
    group.addoption("--solver", help="test this component only")
    group.addoption("--package-version", default="dev")


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "component" not in metafunc.fixturenames:
        return
    components: dict[str, Component] = load_project(ROOT).components
    solver_names: list[str] = [name for name, component in components.items() if component.solver]
    selected_solver: str | None = metafunc.config.getoption("--solver")
    if selected_solver:
        if selected_solver not in solver_names:
            raise pytest.UsageError(
                f"--solver {selected_solver}: choose from {', '.join(solver_names)}"
            )
        solver_names = [selected_solver]
    if "instance" in metafunc.fixturenames:
        # A model using a solver's own include file runs only with that solver.
        test_cases: list[tuple[Component, str]] = []
        ids: list[str] = []
        instance: str
        name: str
        for instance in brute_force.CASES:
            prefix: str = instance.partition("_")[0]
            for name in solver_names:
                if prefix in {"gecode", "chuffed"} and prefix != name:
                    continue
                test_cases.append((components[name], instance))
                ids.append(f"{name}-{instance}")
        metafunc.parametrize(("component", "instance"), test_cases, ids=ids)
        return
    metafunc.parametrize("component", [components[name] for name in solver_names], ids=solver_names)


@pytest.fixture(scope="session")
def project() -> Project:
    return load_project(ROOT)


@pytest.fixture(scope="session")
def version(pytestconfig: pytest.Config) -> str:
    return pytestconfig.getoption("--package-version")


@pytest.fixture(scope="session")
def engine(pytestconfig: pytest.Config) -> ContainerEngine | None:
    """The verified engine that runs the image, or None for the archive."""
    if pytestconfig.getoption("--target") == "archive":
        return None
    return open_engine(pytestconfig.getoption("--engine"))


@pytest.fixture(scope="session")
def unpacked(
    pytestconfig: pytest.Config,
    project: Project,
    version: str,
    tmp_path_factory: pytest.TempPathFactory,
) -> Path:
    """The archive, unpacked to a new directory with a space in its name."""
    archive: Path = archive_path(project, pytestconfig.getoption("--engine"), version)
    directory: Path = tmp_path_factory.mktemp("open constraint")
    tar: tarfile.TarFile
    with tarfile.open(archive) as tar:
        tar.extractall(directory, filter="data")
    tree: Path
    (tree,) = directory.iterdir()
    return tree


@pytest.fixture(scope="session")
def tree(
    engine: ContainerEngine | None,
    unpacked: Path,
    version: str,
    tmp_path_factory: pytest.TempPathFactory,
) -> Path:
    """The files that the target runs: those in the runtime image, or the unpacked archive."""
    if engine is None:
        return unpacked
    directory: Path = tmp_path_factory.mktemp("image")
    engine.export(runtime_image(version), "/opt/minizinc", directory)
    return directory


@pytest.fixture(scope="session")
def create_test_target(
    engine: ContainerEngine | None, version: str, request: pytest.FixtureRequest
) -> CreateTestTarget:
    def make(user: str | None = None) -> ContainerTarget | TreeTarget:
        if engine is None:
            return tree_target(request.getfixturevalue("unpacked") / "bin" / "minizinc")
        return ContainerTarget(engine, runtime_image(version), MODELS, user)

    return make


@pytest.fixture
def run_solver(create_test_target: CreateTestTarget, component: Component) -> RunSolver:
    """Runs a model with the solver under test, and makes the checks that hold for every run."""

    def run(model_file: str, *solver_args: str, **options: Unpack[SolveOptions]) -> Result:
        assert component.solver is not None
        solver_result: Result = create_test_target().solve(
            component.solver.id, model_file, *solver_args, **options
        )
        assert solver_result.bad_lines == []
        assert solver_result.leftover == 0
        return solver_result

    return run


@pytest.fixture
def select_solver(pytestconfig: pytest.Config, project: Project) -> Callable[[str], str]:
    """For a test of one solver: its ID, or a skip if another solver was chosen."""

    def choose(name: str) -> str:
        if pytestconfig.getoption("--solver") not in (None, name):
            pytest.skip("another solver was chosen")
        solver: Solver | None = project.components[name].solver
        assert solver is not None
        return solver.id

    return choose
