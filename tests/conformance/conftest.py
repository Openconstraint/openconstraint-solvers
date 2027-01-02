"""Chooses what to test: the image on Docker or Podman, or the archive unpacked on this machine."""

import tarfile
from pathlib import Path
from typing import Unpack

import brute_force
import pytest
from harness import RunSolver, SelectSolver, SolveOptions, SolveWith, Target, tree_target

from ocs.internal.engine import NAMES, ContainerEngine, default_engine, open_engine
from ocs.internal.manifest import Component, Solver
from ocs.internal.minizinc.runner import ContainerTarget, Result
from ocs.internal.package.distribution import archive_path, runtime_image
from ocs.internal.project import Project, load_project

ROOT: Path = Path(__file__).parents[2]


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
def target(
    engine: ContainerEngine | None, project: Project, version: str, request: pytest.FixtureRequest
) -> Target:
    """MiniZinc in the runtime image, or in the unpacked archive."""
    if engine is None:
        # Requested only here, because few tests of an image need the archive.
        unpacked: Path = request.getfixturevalue("unpacked")
        return tree_target(project, unpacked / "bin" / "minizinc")
    return ContainerTarget(engine, runtime_image(version), brute_force.MODELS)


def solve_cleanly(
    target: Target,
    solver: str,
    model_file: str,
    *solver_args: str,
    **options: Unpack[SolveOptions],
) -> Result:
    """Run a model, and make the checks that hold for every run."""
    solver_result: Result = target.solve(solver, model_file, *solver_args, **options)
    assert solver_result.bad_lines == []
    assert solver_result.leftover == 0
    return solver_result


@pytest.fixture
def run_solver(target: Target, component: Component) -> RunSolver:
    """Runs a model with the solver under test."""

    def run(model_file: str, *solver_args: str, **options: Unpack[SolveOptions]) -> Result:
        assert component.solver is not None
        return solve_cleanly(target, component.solver.id, model_file, *solver_args, **options)

    return run


@pytest.fixture
def select_solver(pytestconfig: pytest.Config, project: Project) -> SelectSolver:
    def choose(name: str) -> str:
        if pytestconfig.getoption("--solver") not in (None, name):
            pytest.skip("another solver was chosen")
        solver: Solver | None = project.components[name].solver
        assert solver is not None
        return solver.id

    return choose


@pytest.fixture
def solve_with(target: Target, select_solver: SelectSolver) -> SolveWith:
    """For a test of one solver: runs a model with it, or skips if another solver was chosen."""

    def run(
        name: str, model_file: str, *solver_args: str, **options: Unpack[SolveOptions]
    ) -> Result:
        return solve_cleanly(target, select_solver(name), model_file, *solver_args, **options)

    return run
