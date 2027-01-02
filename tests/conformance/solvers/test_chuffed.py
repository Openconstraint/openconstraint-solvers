"""What Chuffed must refuse, and its search without explanations."""

import brute_force
import checkers
import pytest
from harness import SolveWith

from ocs.internal.minizinc.runner import Result


@pytest.mark.parametrize(
    ("from_node", "to_node"),
    [([1, 2, 1], [2, 3, 2]), ([1, 2, 2], [2, 3, 1]), ([1, 2, 3], [2, 3, 3])],
    ids=["same", "reversed", "loop"],
)
def test_chuffed_tree_refuses(
    solve_with: SolveWith, from_node: list[int], to_node: list[int]
) -> None:
    """Chuffed finds an edge by its nodes, so it would lose trees or crash for these graphs."""
    graph: str = f"nodes = 3; from_node = {from_node}; to_node = {to_node}; weight = [2, 1, 2];"
    solver_result: Result = solve_with("chuffed", "chuffed_tree/model.mzn", "-a", "-D", graph)
    assert (solver_result.solutions, solver_result.status) == ([], "ERROR")


def test_chuffed_refuses_large_integers(solve_with: SolveWith) -> None:
    solver_result: Result = solve_with("chuffed", "chuffed_wide_integers/model.mzn")
    assert (solver_result.solutions, solver_result.status) == ([], "ERROR")


def test_chuffed_without_explanations(solve_with: SolveWith) -> None:
    """With --lazy off, all_different in a condition must not write explanations."""
    instance: str = "separate_rooms/one_group.json"
    solver_result: Result = solve_with(
        "chuffed", "separate_rooms/model.mzn", "-a", "--lazy", "off", data=instance
    )
    expected_solutions: frozenset[str] = brute_force.find_solutions_by_brute_force(instance)
    assert checkers.compare_solution_sets(solver_result, expected_solutions, True) == []
    assert (solver_result.errors, solver_result.exit_code) == ([], 0)
