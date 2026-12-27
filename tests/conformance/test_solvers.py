"""Every solver through `minizinc --json-stream`, against what its manifest declares.

An undeclared capability is tested too: it must fail clearly, and never give a wrong answer.
"""

import json
import subprocess
from itertools import product

import checkers
import pytest
import reference
from known_failures import mark_known_failure

from ocs.assemble import NAME
from ocs.runner import Result

# One worker runs these one after the other, so that they do not disturb each other's timing.
timing = pytest.mark.xdist_group("timing")

# Stopping a solver must also stop the threads or processes it started for `-p`.
one_or_two_threads = pytest.mark.parametrize("args", [(), ("-p", "2")], ids=["p1", "p2"])

# Free search may change the order of the solutions, but not their number.
fixed_or_free_search = pytest.mark.parametrize("args", [(), ("-f",)], ids=["fixed", "free"])


FLOAT_MODELS: set[str] = {
    "bulk_order/model.mzn",
    "float_distance/model.mzn",
    "float_hint/model.mzn",
    "float_lookup/model.mzn",
    "float_observations/model.mzn",
    "float_ranking/model.mzn",
    "float_trend/model.mzn",
    "load_alarm/model.mzn",
    "load_order/model.mzn",
    "price_alerts/model.mzn",
    "price_cap/model.mzn",
    "tariff/model.mzn",
    "whole_price/model.mzn",
}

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


def declares(component, capability: str) -> bool:
    return capability in component.solver.capabilities


def test_version_matches_pin(component, engine, tree, version):
    if engine is None:
        minizinc = [tree / "bin" / "minizinc"]
    else:
        minizinc = engine.run_command(f"{NAME}:{version}")  # with the image's own entrypoint
    done = subprocess.run([*minizinc, "--solvers-json"], capture_output=True, check=True)
    versions = {solver["id"]: solver["version"] for solver in json.loads(done.stdout)}
    # CBC reports "2.10.13/1.17.11", with the version of Clp. SCIP reports four numbers, "10.1.0.0".
    reported = versions[component.solver.id].partition("/")[0]
    assert reported in (component.version, f"{component.version}.0")


def test_satisfaction(solve):
    result = solve("queens/model.mzn")
    assert len(result.solutions) == 1
    assert checkers.queens(result.solutions[0])
    # MiniZinc gives no status when it stops at the first solution.
    assert (result.status, result.exit_code) == (None, 0)


def test_optimisation(solve):
    result = solve("knapsack/model.mzn")
    assert checkers.knapsack(result.solutions[-1])
    assert checkers.knapsack_value(result.solutions[-1]) == checkers.KNAPSACK_OPTIMUM
    assert (result.status, result.exit_code) == ("OPTIMAL_SOLUTION", 0)


def test_solution_set(component, solve, instance, request):
    complete = declares(component, "all_solutions")
    args = ("-a",) if complete else ()
    model = instance.partition("/")[0] + "/model.mzn"
    # The limit only stops runs that never end. CP-SAT needs 4 s for exam_ranking on a fast machine,
    # because it finds each solution about 2,000 times, and more than 10 s on GitHub's runners.
    result = solve(model, "--time-limit", "60000", *args, data=instance)
    problems = checkers.solution_set_problems(result, reference.stored(instance), complete)
    # CP-SAT replaces a float variable that is equal to an integer, and must find all solutions.
    replaced: bool = component.name == "or-tools" and model == "whole_price/model.mzn"
    if model in FLOAT_MODELS and not declares(component, "float_vars") and not replaced:
        mark_known_failure(request, component.name, instance, result, problems)
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")
        return

    # These forms are unsupported in the pinned libraries. Require a clear diagnostic.
    if instance == "last_shift/pattern.json":
        diagnostic = "without built-in Gecode, cannot parse regular expression"
    elif instance == "signal_order/longer.json" and component.name in {"cbc", "highs", "scip"}:
        diagnostic = "arrays of different lengths"
    elif component.name == "gecode" and instance in {
        "crane_work/reified.json",
        "optional_cranes/reified.json",
    }:
        diagnostic = "gecode_cumulatives_flex"
    else:
        diagnostic = None
    if diagnostic:
        assert result.exit_code == 1 and not result.solutions and result.status is None
        assert len(result.errors) == 1 and diagnostic in result.errors[0]
        return

    mark_known_failure(request, component.name, instance, result, problems)
    assert result.errors == []
    assert result.exit_code == 0
    assert problems == []


@pytest.mark.parametrize(
    "model, cost, optimum",
    [
        ("tsp", checkers.tsp, 15),
        ("warehouse_location", checkers.warehouse_location, 18),
        ("job_shop", checkers.job_shop, 7),
        ("bin_packing_opt", checkers.bin_packing, 3),
        ("graph_coloring", checkers.graph_coloring, 3),
    ],
)
def test_classic_minimisation(solve, model, cost, optimum):
    result = solve(f"{model}/model.mzn", "--time-limit", "10000", "--output-objective")
    assert (result.exit_code, result.errors, result.status) == (0, [], "OPTIMAL_SOLUTION")
    assert result.solutions
    for solution in result.solutions:
        value = cost(solution)
        assert value is not None, solution
        assert type(solution["_objective"]) is int
        assert value == solution["_objective"], solution
    assert result.solutions[-1]["_objective"] == optimum


@pytest.mark.parametrize("sign", [1, -1])
def test_negative_optimum(solve, sign):
    """Picat SAT lost solutions once the search for the optimum had fixed the sign of a variable."""
    result = solve("negative_optimum/model.mzn", "--output-objective", "-D", f"sign = {sign};")
    assert result.solutions
    assert (result.solutions[-1]["x"], result.solutions[-1]["_objective"]) == (sign, 4)
    assert (result.status, result.exit_code) == ("OPTIMAL_SOLUTION", 0)


def test_infeasible(solve):
    result = solve("pigeonhole/model.mzn")
    assert result.solutions == []
    assert (result.status, result.exit_code) == ("UNSATISFIABLE", 0)


@fixed_or_free_search
def test_all_solutions(component, solve, args):
    result = solve("enumerate/model.mzn", "-a", *args)
    distinct = {tuple(solution["x"]) for solution in result.solutions}
    assert all(map(checkers.enumerate_, result.solutions))
    assert len(distinct) == len(result.solutions)
    if declares(component, "all_solutions"):
        assert len(distinct) == checkers.ENUMERATE_COUNT
        assert result.status == "ALL_SOLUTIONS"
    else:
        # One solution and no status: "satisfied", without a claim about the others.
        assert result.solutions
        assert (result.status, result.exit_code) == (None, 0)


@fixed_or_free_search
def test_num_solutions(component, solve, args):
    result = solve("enumerate/model.mzn", "-n", "2", *args)
    if declares(component, "num_solutions"):
        assert len({tuple(solution["x"]) for solution in result.solutions}) == 2
        assert len(result.solutions) == 2
        assert all(map(checkers.enumerate_, result.solutions))
        assert result.exit_code == 0
    else:
        assert result.exit_code != 0
        assert any("`-n'" in error for error in result.errors)


def test_intermediate_solutions(component, solve):
    result = solve("knapsack/model.mzn", "-i")
    assert all(map(checkers.knapsack, result.solutions))
    values = [checkers.knapsack_value(solution) for solution in result.solutions]
    assert values == sorted(values)
    assert values[-1] == checkers.KNAPSACK_OPTIMUM
    if declares(component, "intermediate_solutions"):
        assert len(values) >= 2


def test_sets(component, solve):
    result = solve("sets/model.mzn", "--time-limit", "10000")
    if declares(component, "set_vars"):
        assert len(result.solutions) == 1
        assert checkers.sets(result.solutions[0])
    else:
        assert result.solutions == []
        assert result.status != "UNSATISFIABLE"


def test_introduced_output_variables(component, solve):
    """MiniZinc introduces the variables that a set is made of. Picat CP did not try all values."""
    if not declares(component, "all_solutions"):
        pytest.skip("it cannot look for all solutions")
    result = solve("pairs/model.mzn", "-a")
    assert sorted(sorted(solution["s"]) for solution in result.solutions) == [
        [1, 2],
        [1, 3],
        [2, 3],
    ]
    assert (result.status, result.exit_code) == ("ALL_SOLUTIONS", 0)


@fixed_or_free_search
def test_search_annotation(component, solve, args):
    """Picat's engine loses solutions if a program labels its variables in more than one step."""
    if not declares(component, "all_solutions"):
        pytest.skip("it cannot look for all solutions")
    result = solve("annotation/model.mzn", "-a", *args)
    assert sorted(solution["x"] for solution in result.solutions) == [
        [0, 1, 1],
        [1, 0, 1],
        [1, 1, 0],
    ]
    assert (result.status, result.exit_code) == ("ALL_SOLUTIONS", 0)


def test_split_annotation(solve):
    """Picat's engine never stops if it splits a domain that has negative numbers."""
    result = solve("split/model.mzn", "--time-limit", "10000")
    assert len(result.solutions) == 1
    x, y = result.solutions[0]["x"], result.solutions[0]["y"]
    assert {x, y} < {-3, -2, -1} and x != y
    assert (result.status, result.exit_code) == (None, 0)


@pytest.mark.parametrize("strategy", SEARCH_STRATEGIES)
def test_search_strategy(component, solve, strategy: str, request):
    """MiniZinc search, restart, warm-start and LNS annotations must keep the solution set."""
    complete: bool = declares(component, "all_solutions")
    args: tuple[str, ...] = ("-a",) if complete else ()
    expected: list[str] = sorted(map(reference.canonical, reference.search_strategy()))
    result: Result = solve(
        "search_strategy/model.mzn",
        "--time-limit",
        "3000",
        *args,
        "-D",
        f'strategy = "{strategy}";',
    )
    problems: list[str] = checkers.solution_set_problems(result, expected, complete)
    mark_known_failure(request, component.name, f"search_strategy/{strategy}", result, problems)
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
    problems: list[str] = []
    if result.status != "OPTIMAL_SOLUTION":
        problems.append(f"status {result.status} instead of OPTIMAL_SOLUTION")
    if not result.solutions:
        problems.append("no solution")
    else:
        best: dict = result.solutions[-1]
        if best.get("x") != [0, -1, 2] or best.get("_objective") != 4:
            problems.append(f"wrong optimum: {best}")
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


@fixed_or_free_search
@pytest.mark.parametrize("model", checkers.DIVISION_CASES)
def test_negative_division(component, solve, model, args, request):
    """MiniZinc rounds division and remainder towards zero."""
    cases = checkers.DIVISION_CASES[model]
    names = ["x", "y", "quotient", "remainder"]
    if len(cases[0]) == 3:
        names.remove("y")
    expected = [reference.canonical(dict(zip(names, case, strict=True))) for case in cases]
    result = solve(f"{model}/model.mzn", "-a", *args)
    complete = declares(component, "all_solutions")
    problems = checkers.solution_set_problems(result, expected, complete)
    mark_known_failure(request, component.name, model, result, problems)
    assert problems == []


def test_floats(component, solve):
    # Gecode finds good solutions but never finishes, so it needs the limit.
    result = solve("floats/model.mzn", "--time-limit", "4000")
    if declares(component, "float_vars"):
        assert result.solutions
        assert all(map(checkers.floats, result.solutions))
        assert result.status in (None, "OPTIMAL_SOLUTION")
        if result.status == "OPTIMAL_SOLUTION":
            best = checkers.floats_value(result.solutions[-1])
            assert best == pytest.approx(checkers.FLOATS_OPTIMUM, abs=checkers.TOLERANCE)
    else:
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")


@pytest.mark.parametrize(
    ("sign", "low_cost", "high_cost", "expected_x", "expected_cost"),
    [
        (1, 0.0, 3.0, 6, 3.0),
        (-1, 2.0, 5.0, 4, 2.0),
    ],
    ids=["upper", "lower"],
)
def test_float_bound_optimisation(
    component,
    solve,
    sign: int,
    low_cost: float,
    high_cost: float,
    expected_x: int,
    expected_cost: float,
):
    """CP-SAT must refuse the float variable, not take it for the objective and drop its bounds."""
    defs: str = f"sign = {sign}; low_cost = {low_cost}; high_cost = {high_cost};"
    result: Result = solve(
        "float_bound_opt/model.mzn", "--time-limit", "10000", "--output-objective", "-D", defs
    )
    if not declares(component, "float_vars"):
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")
        return
    assert (result.exit_code, result.errors, result.status) == (0, [], "OPTIMAL_SOLUTION")
    assert result.solutions
    best: dict = result.solutions[-1]
    assert best["x"] == expected_x
    assert best["cost"] == pytest.approx(expected_cost, abs=checkers.TOLERANCE)
    assert best["_objective"] == sign * expected_x


@pytest.mark.parametrize(
    ("rate", "fee", "low_cost", "high_cost", "most", "excluding"),
    [
        (0.5, 0.0, 0.0, 3.0, 3, True),
        (0.5, 0.0, 4.25, 1000.0, 2, True),  # no solution, because a is at most 2
        (0.5, 0.0, -1000.0, 1000.0, 3, False),
        (0.5, 0.0, 0.0, 4.0, 2, False),  # the bound excludes nothing, because a is at most 2
        (1.1, 0.7, -1000.0, 1000.0, 3, False),  # MiniZinc rounds the bounds that it computes
    ],
    ids=["upper", "lower", "loose", "fewer", "rounded"],
)
def test_float_objective(
    component,
    solve,
    rate: float,
    fee: float,
    low_cost: float,
    high_cost: float,
    most: int,
    excluding: bool,
):
    """CP-SAT supports a float objective, but only if its bounds exclude nothing."""
    bounds: str = f"low_cost = {low_cost}; high_cost = {high_cost};"
    defs: str = f"rate = {rate}; fee = {fee}; {bounds} most = {most};"
    result: Result = solve("float_objective/model.mzn", "--time-limit", "10000", "-D", defs)
    cp_sat: bool = component.name == "or-tools"
    if not declares(component, "float_vars") and (excluding or not cp_sat):
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")
        return
    assert (result.exit_code, result.errors) == (0, [])
    costs: list[float] = [rate * a + rate * b + fee for a, b in product(range(most + 1), range(7))]
    allowed: list[float] = [cost for cost in costs if low_cost <= cost <= high_cost]
    if not allowed:
        assert (result.status, result.solutions) == ("UNSATISFIABLE", [])
        return
    # CP-SAT 9.15 does not say that the optimum of a float objective is one.
    assert result.status == (None if cp_sat else "OPTIMAL_SOLUTION")
    best: float = max(allowed)
    solution: dict = result.solutions[-1]
    assert 0 <= solution["a"] <= most and 0 <= solution["b"] <= 6
    assert rate * (solution["a"] + solution["b"]) + fee == pytest.approx(
        best, abs=checkers.TOLERANCE
    )
    assert solution["cost"] == pytest.approx(best, abs=checkers.TOLERANCE)


@pytest.mark.parametrize(
    ("high_cost", "expected_x"),
    [(1000000.4999, 999999), (1000000.5, 1000000)],
    ids=["excluding", "exact"],
)
def test_large_float_bound(component, solve, high_cost: float, expected_x: int):
    """A bound that excludes a value must not pass for a rounding error because it is large."""
    result: Result = solve(
        "large_float_bound/model.mzn", "--time-limit", "10000", "-D", f"high_cost = {high_cost};"
    )
    cp_sat: bool = component.name == "or-tools"
    excluding: bool = expected_x < 1000000
    if not declares(component, "float_vars") and (excluding or not cp_sat):
        assert result.solutions == []
        assert result.status in ("ERROR", "UNKNOWN")
        return
    assert (result.exit_code, result.errors) == (0, [])
    # CP-SAT 9.15 does not say that the optimum of a float objective is one.
    assert result.status == (None if cp_sat else "OPTIMAL_SOLUTION")
    assert result.solutions[-1]["x"] == expected_x


@pytest.mark.parametrize(
    "form",
    [
        "xorall",
        "iffall",
        "bool2int",
        "sum",
        "count",
        "predicate",
        "predicate_array",
        "index",
        "tuple",
        "concatenation",
        "array1d",
        "equal_arrays",
        "order_of_arrays",
        "local_array",
        "nested_local_array",
        "branch",
        "function",
        "function_bool2int",
    ],
)
def test_unneeded_local_variable(solve, form: str):
    """MiniZinc must refuse a local variable that may be unneeded, and not lose weights silently."""
    result: Result = solve("unneeded_price/model.mzn", "-D", f'form = "{form}";')
    assert (result.solutions, result.status, result.exit_code) == ([], None, 1)
    assert len(result.errors) == 1
    assert "free variable in non-positive context" in result.errors[0]


def test_guarded_inverse(solve):
    """Without an unconditional definition, reusing the inverse would also admit b = false."""
    data: str = "guarded = true;"
    result: Result = solve("reused_inverse/model.mzn", "-D", data)
    assert (result.solutions, result.status, result.exit_code) == ([], None, 1)
    assert len(result.errors) == 1
    assert "free variable in non-positive context" in result.errors[0]


def test_reused_local_variable(solve):
    """MiniZinc must refuse the second use of a rule if its price is free after the first."""
    data: str = "form = 6; lightest = -3; unsigned = false;"
    result: Result = solve("insured_parcel/model.mzn", "-D", data)
    assert (result.solutions, result.status, result.exit_code) == ([], None, 1)
    assert len(result.errors) == 1
    assert "free variable in non-positive context" in result.errors[0]


@pytest.mark.parametrize("divisor", ["lowest", "highest", "always"])
@pytest.mark.parametrize("name", ["chuffed", "or-tools"])
def test_zero_divisor(make_target, project, pytestconfig, name: str, divisor: str):
    """FlatZinc in which 0 is the only divisor left. MiniZinc excludes it in most models."""
    if pytestconfig.getoption("--solver") not in (None, name):
        pytest.skip("another solver was chosen")
    solver: str = project.components[name].solver.id
    result: Result = make_target().solve(solver, f"zero_divisor/{divisor}.fzn")
    assert (result.status, result.solutions, result.bad_lines) == ("UNSATISFIABLE", [], [])
    assert (result.errors, result.exit_code) == ([], 0)


def test_chuffed_without_explanations(make_target, project, pytestconfig):
    """With --lazy off, all_different in a condition must not write explanations."""
    if pytestconfig.getoption("--solver") not in (None, "chuffed"):
        pytest.skip("another solver was chosen")
    solver: str = project.components["chuffed"].solver.id
    model: str = "separate_rooms/model.mzn"
    instance: str = "separate_rooms/one_group.json"
    result: Result = make_target().solve(solver, model, "-a", "--lazy", "off", data=instance)
    assert checkers.solution_set_problems(result, reference.stored(instance), True) == []
    assert (result.errors, result.exit_code) == ([], 0)


@pytest.mark.parametrize(
    ("from_node", "to_node"),
    [([1, 2, 1], [2, 3, 2]), ([1, 2, 2], [2, 3, 1]), ([1, 2, 3], [2, 3, 3])],
    ids=["same", "reversed", "loop"],
)
def test_chuffed_tree_refuses(
    make_target, project, pytestconfig, from_node: list[int], to_node: list[int]
):
    """Chuffed finds an edge by its nodes, so it would lose trees or crash for these graphs."""
    if pytestconfig.getoption("--solver") not in (None, "chuffed"):
        pytest.skip("another solver was chosen")
    solver: str = project.components["chuffed"].solver.id
    graph: str = f"nodes = 3; from_node = {from_node}; to_node = {to_node}; weight = [2, 1, 2];"
    result: Result = make_target().solve(solver, "chuffed_tree/model.mzn", "-a", "-D", graph)
    assert (result.solutions, result.status) == ([], "ERROR")


def test_gecode_bound_that_leaves_one_value(make_target, project, pytestconfig):
    """Gecode needs two decisions for each tank, and no search for the water."""
    if pytestconfig.getoption("--solver") not in (None, "gecode"):
        pytest.skip("another solver was chosen")
    solver: str = project.components["gecode"].solver.id
    options: tuple[str, ...] = ("--fzn-flags", "-node 1000", "-D", "tanks = 100;")
    result: Result = make_target().solve(solver, "gecode_full_tanks/model.mzn", *options)
    assert (result.status, result.errors, result.exit_code) == (None, [], 0)
    full: dict = {"water": [0.0] * 100, "stone": [1] * 100, "fits": [True] * 100}
    assert result.solutions == [full]


@pytest.mark.parametrize("decide_first", [False, True], ids=["price_first", "condition_first"])
@pytest.mark.parametrize("negative", [False, True], ids=["above_zero", "below_zero"])
def test_gecode_neighbouring_floats(
    make_target, project, pytestconfig, negative: bool, decide_first: bool
):
    """A condition holds for the printed float. Stored solutions would round the floats away."""
    if pytestconfig.getoption("--solver") not in (None, "gecode"):
        pytest.skip("another solver was chosen")
    solver: str = project.components["gecode"].solver.id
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


def test_cumulative(solve):
    result = solve("cumulative01/model.mzn")
    assert len(result.solutions) == 1
    assert checkers.cumulative(result.solutions[0])
    assert (result.status, result.exit_code) == (None, 0)


# Only for Picat, whose bug it was. Other solvers can take much longer.
def test_picat_linear01(make_target, project, pytestconfig):
    if pytestconfig.getoption("--solver") not in (None, "picat"):
        pytest.skip("another solver was chosen")
    result = make_target().solve(project.components["picat"].solver.id, "linear01/model.mzn")
    assert len(result.solutions) == 1
    assert checkers.linear01(result.solutions[0])
    assert (result.status, result.errors, result.exit_code) == (None, [], 0)


@timing
@one_or_two_threads
def test_time_limit(component, solve, args):
    result = solve("golomb/model.mzn", "--time-limit", "3000", *args)
    assert checkers.stopped_problems(result) == []
    assert result.exit_code == 0
    assert result.seconds <= 3 + component.solver.time_limit_grace


# CBC took "out of time" for "infeasible" in one step of pre-processing, see components/cbc/patches.
# That step ends about 13% later than it starts. These limits are 7% apart, so that one of them ends
# in it, even on a machine four times slower than ours. They go to CBC itself: MiniZinc's own
# limit includes the time to flatten the model, which varies too much.
@pytest.mark.parametrize("seconds", [round(0.35 * 1.07**i, 2) for i in range(22)])
def test_cbc_stopped_in_preprocessing(make_target, project, pytestconfig, seconds):
    if pytestconfig.getoption("--solver") not in (None, "cbc"):
        pytest.skip("another solver was chosen")
    solver = project.components["cbc"].solver.id
    result = make_target().solve(solver, "golomb/model.mzn", "--cbcArgs", f"-sec {seconds}")
    assert all(map(checkers.golomb, result.solutions))
    assert result.status == (None if result.solutions else "UNKNOWN")
    assert (result.errors, result.exit_code) == ([], 0)


@timing
@one_or_two_threads
def test_terminate(component, solve, args):
    result = solve("golomb/model.mzn", *args, term_after=2)
    assert all(map(checkers.golomb, result.solutions))
    assert result.status in (None, "UNKNOWN")
    assert result.exit_code == 143
    assert result.seconds <= 2 + component.solver.time_limit_grace
