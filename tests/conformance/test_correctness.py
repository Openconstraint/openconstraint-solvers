"""Every solver through `minizinc --json-stream`, compared with what brute force in Python finds.

test_solution_set compares all solutions of a model, test_optimum those of an optimisation. An
undeclared capability is tested too: it must fail clearly, and never give a wrong answer.
"""

import json

import checkers
import pytest
import reference
from conftest import declares, fixed_or_free_search
from known_failures import mark_known_failure, required_error

from ocs.runner import Result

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


def refuses_floats(component, case: str) -> bool:
    """Whether the solver must refuse the case, because it has float variables."""
    model: str = case.partition("/")[0]
    if model not in FLOAT_MODELS or declares(component, "float_vars"):
        return False
    # CP-SAT also replaces a float variable that is equal to an integer, as in whole_price.
    supported: bool = model == "whole_price" or case in CP_SAT_FLOAT_OBJECTIVES
    return not (component.name == "or-tools" and supported)


def test_solution_set(component, solve, instance: str, request):
    model: str = instance.partition("/")[0]
    find_all: bool = declares(component, "all_solutions") and instance not in ONE_SOLUTION
    args: tuple[str, ...] = ("-a",) if find_all else ()
    data: str | None = instance if instance.endswith(".json") else None
    # The limit only stops runs that never end. CP-SAT needs 4 s for exam_ranking on a fast machine,
    # because it finds each solution about 2,000 times, and more than 10 s on GitHub's runners.
    result: Result = solve(f"{model}/model.mzn", "--time-limit", "60000", *args, data=data)
    valid: frozenset[str] = reference.solutions(instance)
    problems: list[str] = checkers.solution_set_problems(result, valid, find_all)
    if refuses_floats(component, instance):
        mark_known_failure(request, component.name, instance, result, problems)
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")
        return
    diagnostic: str | None = required_error(component.name, instance)
    if diagnostic:
        assert result.exit_code == 1 and not result.solutions and result.status is None
        assert len(result.errors) == 1 and diagnostic in result.errors[0]
        return
    mark_known_failure(request, component.name, instance, result, problems)
    assert result.errors == []
    assert result.exit_code == 0
    assert problems == []


@fixed_or_free_search
@pytest.mark.parametrize("model", ALL_SOLUTIONS_MODELS)
def test_all_solutions(component, solve, model: str, args: tuple[str, ...], request):
    """`-a` also goes to a solver that cannot find all solutions, which must then give one.

    Free search may change the order of the solutions, but not their number.
    """
    result: Result = solve(f"{model}/model.mzn", "-a", *args)
    problems: list[str] = checkers.solution_set_problems(
        result, reference.solutions(model), declares(component, "all_solutions")
    )
    mark_known_failure(request, component.name, model, result, problems)
    assert result.errors == []
    assert result.exit_code == 0
    assert problems == []


@pytest.mark.parametrize("strategy", SEARCH_STRATEGIES)
def test_search_strategy(component, solve, strategy: str, request):
    """MiniZinc search, restart, warm-start and LNS annotations must keep the solution set."""
    find_all: bool = declares(component, "all_solutions")
    args: tuple[str, ...] = ("-a",) if find_all else ()
    result: Result = solve(
        "search_strategy/model.mzn",
        "--time-limit",
        "3000",
        *args,
        "-D",
        f'strategy = "{strategy}";',
    )
    problems: list[str] = checkers.solution_set_problems(
        result, reference.solutions("search_strategy"), find_all
    )
    mark_known_failure(request, component.name, f"search_strategy/{strategy}", result, problems)
    assert result.errors == []
    assert result.exit_code == 0
    assert problems == []


# search_strategy_opt has the strategy as its data, so test_search_strategy_optimisation runs it.
@pytest.mark.parametrize("case", [c for c in checkers.OPTIMA if c != "search_strategy_opt"])
def test_optimum(component, solve, case: str, request):
    """Every solution is right and has its value as the objective, and the last one is optimal."""
    data: dict = checkers.OPTIMA[case][0]
    model: str = case.partition("/")[0]
    defines: str = " ".join(f"{name} = {json.dumps(value)};" for name, value in data.items())
    args: list[str] = ["-D", defines] if data else []
    result: Result = solve(
        f"{model}/model.mzn", "--time-limit", "10000", "--output-objective", *args
    )
    if refuses_floats(component, case):
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")
        return
    # CP-SAT 9.15 does not say that the optimum of a float objective is one.
    proven: bool = not (component.name == "or-tools" and case in CP_SAT_FLOAT_OBJECTIVES)
    problems: list[str] = checkers.optimum_problems(result, case, proven)
    if case == "large_float_bound/exact":
        # CP-SAT has a known failure here, but only for the cost. Its x must be right.
        assert result.solutions[-1]["x"] == 1000000
    mark_known_failure(request, component.name, case, result, problems)
    assert result.errors == []
    assert result.exit_code == 0
    assert problems == []


@pytest.mark.parametrize("strategy", OPT_SEARCH_STRATEGIES)
def test_search_strategy_optimisation(component, solve, strategy: str, request):
    """Search, restart, warm-start and LNS annotations must preserve the proven optimum."""
    result: Result = solve(
        "search_strategy_opt/model.mzn",
        "--time-limit",
        "3000",
        "--output-objective",
        "-D",
        f'strategy = "{strategy}";',
    )
    problems: list[str] = checkers.optimum_problems(result, "search_strategy_opt")
    mark_known_failure(request, component.name, f"search_strategy_opt/{strategy}", result, problems)
    assert result.errors == []
    assert result.exit_code == 0
    assert problems == []


def test_float_search(component, solve):
    """MiniZinc's float_search annotation works on float solvers and fails cleanly elsewhere."""
    result: Result = solve("float_search/model.mzn", "--time-limit", "3000")
    if not declares(component, "float_vars"):
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")
        return
    assert (result.exit_code, result.errors, result.status) == (0, [], None)
    assert len(result.solutions) == 1
    solution: dict = result.solutions[0]
    x: float = solution["x"]
    y: float = solution["y"]
    assert -checkers.TOLERANCE <= x <= 2.0 + checkers.TOLERANCE
    assert -checkers.TOLERANCE <= y <= 2.0 + checkers.TOLERANCE
    assert x + y >= 1.5 - checkers.TOLERANCE


def test_floats(component, solve):
    # Gecode finds good solutions but never finishes, so it needs the limit.
    result: Result = solve("floats/model.mzn", "--time-limit", "4000")
    if declares(component, "float_vars"):
        assert result.solutions
        assert all(map(checkers.floats, result.solutions))
        assert result.status in (None, "OPTIMAL_SOLUTION")
        if result.status == "OPTIMAL_SOLUTION":
            best: float = checkers.floats_value(result.solutions[-1])
            assert best == pytest.approx(checkers.FLOATS_OPTIMUM, abs=checkers.TOLERANCE)
    else:
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")


@pytest.mark.parametrize("divisor", ["lowest", "highest", "always"])
@pytest.mark.parametrize("name", ["chuffed", "or-tools"])
def test_zero_divisor(make_target, only_solver, name: str, divisor: str):
    """FlatZinc in which 0 is the only divisor left. MiniZinc excludes it in most models."""
    solver: str = only_solver(name)
    result: Result = make_target().solve(solver, f"zero_divisor/{divisor}.fzn")
    assert (result.status, result.solutions, result.bad_lines) == ("UNSATISFIABLE", [], [])
    assert (result.errors, result.exit_code) == ([], 0)


def test_chuffed_without_explanations(make_target, only_solver):
    """With --lazy off, all_different in a condition must not write explanations."""
    solver: str = only_solver("chuffed")
    model: str = "separate_rooms/model.mzn"
    instance: str = "separate_rooms/one_group.json"
    result: Result = make_target().solve(solver, model, "-a", "--lazy", "off", data=instance)
    assert checkers.solution_set_problems(result, reference.solutions(instance), True) == []
    assert (result.errors, result.exit_code) == ([], 0)


def test_gecode_bound_that_leaves_one_value(make_target, only_solver):
    """Gecode needs two decisions for each tank, and no search for the water."""
    solver: str = only_solver("gecode")
    options: tuple[str, ...] = ("--fzn-flags", "-node 1000", "-D", "tanks = 100;")
    result: Result = make_target().solve(solver, "gecode_full_tanks/model.mzn", *options)
    assert (result.status, result.errors, result.exit_code) == (None, [], 0)
    full: dict = {"water": [0.0] * 100, "stone": [1] * 100, "fits": [True] * 100}
    assert result.solutions == [full]


@pytest.mark.parametrize("decide_first", [False, True], ids=["price_first", "condition_first"])
@pytest.mark.parametrize("negative", [False, True], ids=["above_zero", "below_zero"])
def test_gecode_neighbouring_floats(make_target, only_solver, negative: bool, decide_first: bool):
    """A condition holds for the printed float. canonical() would round the floats away."""
    solver: str = only_solver("gecode")
    data: str = f"negative = {json.dumps(negative)}; decide_first = {json.dumps(decide_first)};"
    model: str = "gecode_neighbouring_floats/model.mzn"
    result: Result = make_target().solve(solver, model, "-a", "-D", data)
    assert (result.status, result.errors, result.exit_code) == ("ALL_SOLUTIONS", [], 0)
    sign: float = -1.0 if negative else 1.0
    assert sorted((sign * s["price"], s["within"]) for s in result.solutions) == [
        (0.9999999999999998, True),
        (0.9999999999999999, True),
        (1.0, True),
        (1.0000000000000002, False),
    ]


# Only for Picat, whose bug it was. Other solvers can take much longer.
def test_picat_linear01(make_target, only_solver):
    result: Result = make_target().solve(only_solver("picat"), "linear01/model.mzn")
    assert len(result.solutions) == 1
    assert checkers.linear01(result.solutions[0])
    assert (result.status, result.errors, result.exit_code) == (None, [], 0)
