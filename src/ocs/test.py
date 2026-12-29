"""Prepare the package and run the conformance tests."""

import subprocess
import sys
from collections.abc import Callable

from ocs.assemble import assemble
from ocs.internal.distribution import NAME, archive_path
from ocs.internal.engine import ContainerEngine
from ocs.internal.project import BuildError, Project
from ocs.manifest import VERSION

type EngineFactory = Callable[[str], ContainerEngine]
type Run = Callable[..., subprocess.CompletedProcess[bytes] | subprocess.CompletedProcess[str]]


def validate_solver(project: Project, solver: str | None) -> None:
    """Reject unknown or non-solver component names before starting any engine."""
    if solver is None:
        return
    solvers: list[str] = sorted(
        name for name, component in project.components.items() if component.solver is not None
    )
    if solver in solvers:
        return
    if not solvers:
        raise BuildError(f"unknown solver {solver!r}: no components declare a solver")
    choices: str = ", ".join(solvers)
    if solver in project.components:
        raise BuildError(f"component {solver!r} does not declare a solver: choose from {choices}")
    raise BuildError(f"unknown solver {solver!r}: choose from {choices}")


def _check_prepared(
    project: Project,
    target: str,
    built_by: str,
    version: str,
    engine_factory: EngineFactory,
) -> None:
    found: bool = archive_path(project, built_by, version).is_file()
    if target != "archive":
        engine: ContainerEngine = engine_factory(target)
        engine.verify()
        found = (
            found and engine.exists(f"{NAME}:{version}") and engine.exists(f"{NAME}:{version}-dist")
        )
    if not found:
        raise BuildError(
            f"nothing to test, run this first: ocs assemble --engine {built_by} --version {version}"
        )


def run_tests(
    project: Project,
    engine_name: str,
    *,
    target: str | None = None,
    solver: str | None = None,
    version: str = "dev",
    assemble_first: bool = True,
    engine_factory: EngineFactory = ContainerEngine,
    run: Run = subprocess.run,
) -> int:
    validate_solver(project, solver)
    if not VERSION.fullmatch(version):
        raise BuildError(f"version {version!r} cannot be used in an image tag")

    chosen_target: str = target or engine_name
    built_by: str = engine_name if chosen_target == "archive" else chosen_target

    if assemble_first:
        engine: ContainerEngine = engine_factory(built_by)
        engine.verify()
        assemble(project, engine, version)
    else:
        _check_prepared(project, chosen_target, built_by, version, engine_factory)

    command: list[str] = [sys.executable, "-m", "pytest", "tests/conformance", "-n", "4"]
    command += ["--dist", "loadgroup", "--target", chosen_target, "--archive-engine", built_by]
    command += ["--package-version", version]
    if solver is not None:
        command += ["--solver", solver]
    return run(command, cwd=project.root).returncode
