"""Prepare the package and run the conformance tests."""

import subprocess
import sys

from ocs.assemble import assemble, check_version
from ocs.internal.distribution import NAME, archive_path
from ocs.internal.engine import ContainerEngine
from ocs.internal.project import BuildError, Project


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


def _check_prepared(project: Project, engine_name: str, target: str, version: str) -> None:
    found: bool = archive_path(project, engine_name, version).is_file()
    if target == "image":
        engine: ContainerEngine = ContainerEngine(engine_name)
        engine.verify()
        found = (
            found and engine.exists(f"{NAME}:{version}") and engine.exists(f"{NAME}:{version}-dist")
        )
    if not found:
        raise BuildError(
            "nothing to test, run this first: "
            f"ocs assemble --engine {engine_name} --version {version}"
        )


def run_tests(
    project: Project,
    engine_name: str,
    *,
    target: str = "image",
    solver: str | None = None,
    version: str = "dev",
    assemble_first: bool = True,
) -> int:
    validate_solver(project, solver)
    check_version(version)

    if assemble_first:
        engine: ContainerEngine = ContainerEngine(engine_name)
        engine.verify()
        assemble(project, engine, version)
    else:
        _check_prepared(project, engine_name, target, version)

    command: list[str] = [sys.executable, "-m", "pytest", "tests/conformance", "-n", "4"]
    command += ["--dist", "loadgroup", "--engine", engine_name, "--target", target]
    command += ["--package-version", version]
    if solver is not None:
        command += ["--solver", solver]
    return subprocess.run(command, cwd=project.root).returncode
