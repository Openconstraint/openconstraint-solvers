"""Every solver through `minizinc --json-stream`, compared with what brute force in Python finds.

test_solution_set compares all solutions of a model, test_optimum those of an optimisation. An
undeclared capability is tested too: it must fail clearly, and never give a wrong answer.
"""

import json
from collections.abc import Callable
from typing import cast

import brute_force
import checkers
import pytest
from conftest import (
    CreateTestTarget,
    RunSolver,
    declares_capability,
    fixed_or_free_search,
)
from known_failures import get_expected_error_message, mark_known_failure

from ocs.internal.manifest import Component
from ocs.internal.minizinc.runner import Result

# Models with float variables. A solver without them must refuse them.
FLOAT_MODELS: frozenset[str] = frozenset(
    {
        "bulk_order",
        "float_bound_opt",
        "float_distance",
        "float_hint",
        "float_lookup",
        "float_objective",
        "float_observations",
        "float_ranking",
        "float_trend",
        "large_float_bound",
        "load_alarm",
        "load_order",
        "price_alerts",
        "price_cap",
        "tariff",
        "whole_price",
    }
)

# CP-SAT supports a float objective whose bounds exclude nothing, and these have one.
CP_SAT_FLOAT_OBJECTIVES: frozenset[str] = frozenset(
    {
        "float_objective/loose",
        "float_objective/fewer",
        "float_objective/rounded",
        "large_float_bound/exact",
    }
)

# These get no `-a`: their bugs showed when a solver looked for one solution.
ONE_SOLUTION: frozenset[str] = frozenset(
    {
        "cumulative01",  # Picat SAT said "unsatisfiable"
        "pigeonhole",
        "split",  # Picat's engine never stops if it splits a domain that has negative numbers
    }
)

# Milliseconds, for the instances that need more than the usual 60 s. The limit only stops runs that
# never end. MiniZinc leaves helper variables free in exam_ranking, and CP-SAT and Pumpkin go
# through all their values, so they find each solution about 2,000 times. Pumpkin needs 27 s for
# that on a 20-core desktop, and more than 60 s on some of GitHub's runners.
TIME_LIMITS: dict[str, int] = {"exam_ranking/ties.json": 180_000}

# Models that every solver gets `-a` for, with and without free search.
ALL_SOLUTIONS_MODELS: tuple[str, ...] = (
    "enumerate",
    # Picat's engine loses solutions if a program labels its variables in more than one step.
    "annotation",
    "division",
    "division_neg_divisor",
    "division_neg_var_divisor",
    "division_var_divisor",
    "division_zero",
    "division_zero_quotient",
    "division_mixed",
)

SEARCH_STRATEGIES: tuple[str, ...] = (
    "input_order",
    "first_fail",
    "anti_first_fail",
    "smallest",
    "largest",
    "occurrence",
    "most_constrained",
    "max_regret",
    "dom_w_deg",
    "impact",
    "indomain",
    "indomain_min",
    "indomain_max",
    "indomain_middle",
    "indomain_median",
    "indomain_random",
    "indomain_split",
    "indomain_split_random",
    "indomain_reverse_split",
    "indomain_interval",
    "outdomain_min",
    "outdomain_max",
    "outdomain_median",
    "outdomain_random",
    "bool_search",
    "bool_search_random",
    "set_search",
    "set_search_outdomain",
    "seq_search",
    "nested_search",
    "empty_search",
    "nested_empty_search",
    "nested_warm_start",
    "empty_array",
    "matrix_search",
    "partial_int",
    "partial_bool",
    "partial_set",
    "conflicting_hint",
    "restart_luby",
    "restart_geometric",
    "restart_linear",
    "restart_constant",
    "restart_none",
    "warm_start",
    "warm_start_array",
    "relax_and_reconstruct",
)

OPT_SEARCH_STRATEGIES: tuple[str, ...] = (
    "int_search",
    "restart_constant",
    "restart_linear",
    "partial_hint",
    "infeasible_hint",
    "split_search",
    "restart_luby",
    "restart_geometric",
    "restart_none",
    "warm_start",
    "relax_and_reconstruct",
)


def should_reject_float_model(component: Component, case: str) -> bool:
    """Whether the solver must refuse the case, because it has float variables."""
    model_name: str = case.partition("/")[0]
    if model_name not in FLOAT_MODELS or declares_capability(component, "float_vars"):
        return False
    # CP-SAT also replaces a float variable that is equal to an integer, as in whole_price.
    supported: bool = model_name == "whole_price" or case in CP_SAT_FLOAT_OBJECTIVES
    return not (component.name == "or-tools" and supported)


def test_solution_set(
    component: Component, run_solver: RunSolver, instance: str, request: pytest.FixtureRequest
) -> None:
    model_name: str = instance.partition("/")[0]
    find_all_solutions: bool = (
        declares_capability(component, "all_solutions") and instance not in ONE_SOLUTION
    )
    solver_args: tuple[str, ...] = ("-a",) if find_all_solutions else ()
    instance_file: str | None = instance if instance.endswith(".json") else None
    time_limit: str = str(TIME_LIMITS.get(instance, 60_000))
    solver_result: Result = run_solver(
        f"{model_name}/model.mzn", "--time-limit", time_limit, *solver_args, data=instance_file
    )
    expected_solutions: frozenset[str] = brute_force.find_solutions_by_brute_force(instance)
    validation_errors: list[str] = checkers.compare_solution_sets(
        solver_result, expected_solutions, find_all_solutions
    )
    if should_reject_float_model(component, instance):
        mark_known_failure(request, component.name, instance, solver_result, validation_errors)
        assert solver_result.solutions == []
        assert solver_result.status in ("ERROR", "UNKNOWN")
        return
    diagnostic: str | None = get_expected_error_message(component.name, instance)
    if diagnostic:
        assert (
            solver_result.exit_code == 1
            and not solver_result.solutions
            and solver_result.status is None
        )
        assert len(solver_result.errors) == 1 and diagnostic in solver_result.errors[0]
        return
    mark_known_failure(request, component.name, instance, solver_result, validation_errors)
    assert solver_result.errors == []
    assert solver_result.exit_code == 0
    assert validation_errors == []


@fixed_or_free_search
@pytest.mark.parametrize("model_name", ALL_SOLUTIONS_MODELS)
def test_all_solutions(
    component: Component,
    run_solver: RunSolver,
    model_name: str,
    solver_args: tuple[str, ...],
    request: pytest.FixtureRequest,
) -> None:
    """`-a` also goes to a solver that cannot find all solutions, which must then give one.

    Free search may change the order of the solutions, but not their number.
    """
    solver_result: Result = run_solver(f"{model_name}/model.mzn", "-a", *solver_args)
    validation_errors: list[str] = checkers.compare_solution_sets(
        solver_result,
        brute_force.find_solutions_by_brute_force(model_name),
        declares_capability(component, "all_solutions"),
    )
    mark_known_failure(
        request,
        component.name,
        model_name,
        solver_result,
        validation_errors,
        free_search="-f" in solver_args,
    )
    assert solver_result.errors == []
    assert solver_result.exit_code == 0
    assert validation_errors == []


@pytest.mark.parametrize("strategy", SEARCH_STRATEGIES)
def test_search_strategy(
    component: Component, run_solver: RunSolver, strategy: str, request: pytest.FixtureRequest
) -> None:
    """MiniZinc search, restart, warm-start and LNS annotations must keep the solution set."""
    find_all_solutions: bool = declares_capability(component, "all_solutions")
    solver_args: tuple[str, ...] = ("-a",) if find_all_solutions else ()
    solver_result: Result = run_solver(
        "search_strategy/model.mzn",
        "--time-limit",
        "3000",
        *solver_args,
        "-D",
        f'strategy = "{strategy}";',
    )
    validation_errors: list[str] = checkers.compare_solution_sets(
        solver_result,
        brute_force.find_solutions_by_brute_force("search_strategy"),
        find_all_solutions,
    )
    mark_known_failure(
        request, component.name, f"search_strategy/{strategy}", solver_result, validation_errors
    )
    assert solver_result.errors == []
    assert solver_result.exit_code == 0
    assert validation_errors == []


# search_strategy_opt has the strategy as its data, so test_search_strategy_optimisation runs it.
@pytest.mark.parametrize("case", [c for c in checkers.OPTIMA if c != "search_strategy_opt"])
def test_optimum(
    component: Component, run_solver: RunSolver, case: str, request: pytest.FixtureRequest
) -> None:
    """Every solution is right and has its value as the objective, and the last one is optimal."""
    data: checkers.CaseData = checkers.OPTIMA[case][0]
    model_name: str = case.partition("/")[0]
    defines: str = " ".join(f"{name} = {json.dumps(value)};" for name, value in data.items())
    solver_args: list[str] = ["-D", defines] if data else []
    solver_result: Result = run_solver(
        f"{model_name}/model.mzn", "--time-limit", "10000", "--output-objective", *solver_args
    )
    if should_reject_float_model(component, case):
        assert solver_result.solutions == []
        assert solver_result.status in ("ERROR", "UNKNOWN")
        return
    # CP-SAT 9.15 does not say that the optimum of a float objective is one.
    proven: bool = not (component.name == "or-tools" and case in CP_SAT_FLOAT_OBJECTIVES)
    validation_errors: list[str] = checkers.check_optimal_solution(solver_result, case, proven)
    if component.name == "or-tools" and case == "large_float_bound/exact":
        # The known failure is only that 1000000.5 is printed as 1e+06. Do not hide anything else.
        assert solver_result.errors == []
        if validation_errors:
            rounded: dict[str, object] = {"x": 1000000, "cost": 1000000.0, "_objective": 1000000.0}
            assert solver_result.solutions == [rounded]
            # Python finds 1000000.0 equal to 1000000, but only the floats may be rounded.
            assert type(solver_result.solutions[0]["x"]) is int
    mark_known_failure(request, component.name, case, solver_result, validation_errors)
    assert solver_result.errors == []
    assert solver_result.exit_code == 0
    assert validation_errors == []


@pytest.mark.parametrize("strategy", OPT_SEARCH_STRATEGIES)
def test_search_strategy_optimisation(
    component: Component, run_solver: RunSolver, strategy: str, request: pytest.FixtureRequest
) -> None:
    """Search, restart, warm-start and LNS annotations must preserve the proven optimum."""
    solver_result: Result = run_solver(
        "search_strategy_opt/model.mzn",
        "--time-limit",
        "3000",
        "--output-objective",
        "-D",
        f'strategy = "{strategy}";',
    )
    validation_errors: list[str] = checkers.check_optimal_solution(
        solver_result, "search_strategy_opt"
    )
    mark_known_failure(
        request, component.name, f"search_strategy_opt/{strategy}", solver_result, validation_errors
    )
    assert solver_result.errors == []
    assert solver_result.exit_code == 0
    assert validation_errors == []


def test_float_search(component: Component, run_solver: RunSolver) -> None:
    """MiniZinc's float_search annotation works on float solvers and fails cleanly elsewhere."""
    solver_result: Result = run_solver("float_search/model.mzn", "--time-limit", "3000")
    if not declares_capability(component, "float_vars"):
        assert solver_result.solutions == []
        assert solver_result.status in ("ERROR", "UNKNOWN")
        return
    assert (solver_result.exit_code, solver_result.errors, solver_result.status) == (0, [], None)
    assert len(solver_result.solutions) == 1
    solution: dict[str, object] = solver_result.solutions[0]
    x: float = cast(float, solution["x"])
    y: float = cast(float, solution["y"])
    assert -checkers.TOLERANCE <= x <= 2.0 + checkers.TOLERANCE
    assert -checkers.TOLERANCE <= y <= 2.0 + checkers.TOLERANCE
    assert x + y >= 1.5 - checkers.TOLERANCE


def test_floats(component: Component, run_solver: RunSolver) -> None:
    # Gecode finds good solutions but never finishes, so it needs the limit.
    solver_result: Result = run_solver("floats/model.mzn", "--time-limit", "4000")
    if declares_capability(component, "float_vars"):
        assert solver_result.solutions
        assert all(map(checkers.is_valid_floats_solution, solver_result.solutions))
        assert solver_result.status in (None, "OPTIMAL_SOLUTION")
        if solver_result.status == "OPTIMAL_SOLUTION":
            best: float = checkers.calculate_floats_objective(solver_result.solutions[-1])
            assert best == pytest.approx(checkers.FLOATS_OPTIMUM, abs=checkers.TOLERANCE)
    else:
        assert solver_result.solutions == []
        assert solver_result.status in ("ERROR", "UNKNOWN")


@pytest.mark.parametrize("divisor", ["lowest", "highest", "always"])
@pytest.mark.parametrize("name", ["chuffed", "or-tools"])
def test_zero_divisor(
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
    name: str,
    divisor: str,
) -> None:
    """FlatZinc in which 0 is the only divisor left. MiniZinc excludes it in most models."""
    solver: str = select_solver(name)
    solver_result: Result = create_test_target().solve(solver, f"zero_divisor/{divisor}.fzn")
    assert (solver_result.status, solver_result.solutions, solver_result.bad_lines) == (
        "UNSATISFIABLE",
        [],
        [],
    )
    assert (solver_result.errors, solver_result.exit_code) == ([], 0)


def test_chuffed_without_explanations(
    create_test_target: CreateTestTarget, select_solver: Callable[[str], str]
) -> None:
    """With --lazy off, all_different in a condition must not write explanations."""
    solver: str = select_solver("chuffed")
    model_file: str = "separate_rooms/model.mzn"
    instance: str = "separate_rooms/one_group.json"
    solver_result: Result = create_test_target().solve(
        solver, model_file, "-a", "--lazy", "off", data=instance
    )
    assert (
        checkers.compare_solution_sets(
            solver_result, brute_force.find_solutions_by_brute_force(instance), True
        )
        == []
    )
    assert (solver_result.errors, solver_result.exit_code) == ([], 0)


def test_gecode_bound_that_leaves_one_value(
    create_test_target: CreateTestTarget, select_solver: Callable[[str], str]
) -> None:
    """Gecode needs two decisions for each tank, and no search for the water."""
    solver: str = select_solver("gecode")
    options: tuple[str, ...] = ("--fzn-flags", "-node 1000", "-D", "tanks = 100;")
    solver_result: Result = create_test_target().solve(
        solver, "gecode_full_tanks/model.mzn", *options
    )
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)
    full: dict[str, object] = {"water": [0.0] * 100, "stone": [1] * 100, "fits": [True] * 100}
    assert solver_result.solutions == [full]


@pytest.mark.parametrize("decide_first", [False, True], ids=["price_first", "condition_first"])
@pytest.mark.parametrize("negative", [False, True], ids=["above_zero", "below_zero"])
def test_gecode_neighbouring_floats(
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
    negative: bool,
    decide_first: bool,
) -> None:
    """A condition holds for the printed float. normalize_solution() would round the floats away."""
    solver: str = select_solver("gecode")
    data: str = f"negative = {json.dumps(negative)}; decide_first = {json.dumps(decide_first)};"
    model_file: str = "gecode_neighbouring_floats/model.mzn"
    solver_result: Result = create_test_target().solve(solver, model_file, "-a", "-D", data)
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (
        "ALL_SOLUTIONS",
        [],
        0,
    )
    sign: float = -1.0 if negative else 1.0
    assert sorted(
        (sign * cast(float, s["price"]), s["within"]) for s in solver_result.solutions
    ) == [
        (0.9999999999999998, True),
        (0.9999999999999999, True),
        (1.0, True),
        (1.0000000000000002, False),
    ]


# Only for Picat, whose bug it was. Other solvers can take much longer.
def test_picat_linear01(
    create_test_target: CreateTestTarget, select_solver: Callable[[str], str]
) -> None:
    solver_result: Result = create_test_target().solve(select_solver("picat"), "linear01/model.mzn")
    assert len(solver_result.solutions) == 1
    assert checkers.is_valid_linear01_solution(solver_result.solutions[0])
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)
