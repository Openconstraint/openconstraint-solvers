"""What the tests share: the types of the fixtures in conftest.py, and marks.

Import these from here and not from conftest. tests/unit has a conftest too, and Python keeps only
one module of that name.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Protocol, TypedDict, Unpack

import pytest
from brute_force import MODELS

from ocs.internal.manifest import Component
from ocs.internal.minizinc.runner import ContainerTarget, Result, TreeTarget
from ocs.internal.project import Project

# Free search may change the order of the solutions, but not their number.
fixed_or_free_search: pytest.MarkDecorator = pytest.mark.parametrize(
    "solver_args", [(), ("-f",)], ids=["fixed", "free"]
)

# One worker runs these one after the other, so that they do not disturb each other's timing.
timing: pytest.MarkDecorator = pytest.mark.xdist_group("timing")

type Target = ContainerTarget | TreeTarget

# For a test of one solver: its ID by its name, or a skip if another solver was chosen.
type SelectSolver = Callable[[str], str]


class SolveOptions(TypedDict, total=False):
    data: str | None
    term_after: float | None


class RunSolver(Protocol):
    def __call__(
        self, model_file: str, *solver_args: str, **options: Unpack[SolveOptions]
    ) -> Result: ...


class SolveWith(Protocol):
    def __call__(
        self, name: str, model_file: str, *solver_args: str, **options: Unpack[SolveOptions]
    ) -> Result: ...


def tree_target(project: Project, minizinc: Path) -> TreeTarget:
    """MiniZinc outside a container, with the limit that suits each solver."""
    java_solvers: frozenset[str] = frozenset(
        component.solver.id
        for component in project.components.values()
        if component.solver and "jre" in component.needs
    )
    return TreeTarget(minizinc, MODELS, java_solvers)


def declares_capability(component: Component, capability: str) -> bool:
    assert component.solver is not None
    return capability in component.solver.capabilities
