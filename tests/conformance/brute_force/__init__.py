"""Finds all solutions of small models by brute force, in plain Python.

Each function in these modules has the name of a model, tests/models/<name>/model.mzn, and takes
the data of one of its instances, the JSON files next to it. MiniZinc reads the same files. Only the
data is shared: a function tries all values of the decision variables, and says in its own way which
ones are right.

A case is an instance, such as "sudoku/first_row.json", or a model without data, such as "pairs".
"""

import json
from collections.abc import Callable, Iterator, Mapping
from functools import cache
from inspect import isfunction, signature
from pathlib import Path
from typing import cast

from ocs.internal.minizinc.output import decode_minizinc_value

from . import arithmetic, counting, graphs, logic, ordering, packing, sets

MODELS: Path = Path(__file__).parents[2] / "models"
INSTANCES: list[str] = sorted(str(path.relative_to(MODELS)) for path in MODELS.glob("*/*.json"))
MODELS_WITHOUT_DATA: tuple[str, ...] = (
    "annotation",
    "cumulative01",
    "division",
    "division_mixed",
    "division_neg_divisor",
    "division_neg_var_divisor",
    "division_var_divisor",
    "division_zero",
    "division_zero_quotient",
    "enumerate",
    "pairs",
    "pigeonhole",
    "second_guest",
    "split",
)
CASES: list[str] = sorted([*INSTANCES, *MODELS_WITHOUT_DATA])

# By model name. It holds some helpers too, which no model is named after.
FUNCTIONS: dict[str, Callable[..., Iterator[dict[str, object]]]] = {
    name: function
    for module in (arithmetic, counting, graphs, logic, ordering, packing, sets)
    for name, function in vars(module).items()
    if isfunction(function) and function.__module__ == module.__name__
}


def normalize_solution(solution: Mapping[str, object]) -> str:
    """The same text for equal solutions. Unlike Python's ==, it tells true from 1."""
    # Scalar float outputs lie on a quarter-unit grid. CBC can print 1.7500000000000002, and HiGHS
    # -0.0, which + 0.0 turns into 0.0.
    solution = {
        key: round(value, 8) + 0.0 if isinstance(value, float) else value
        for key, value in solution.items()
    }
    return json.dumps(solution, sort_keys=True, default=lambda members: {"set": sorted(members)})


@cache
def find_solutions_by_brute_force(case: str) -> frozenset[str]:
    """All solutions of a case, each as the text that normalize_solution() makes of it."""
    function: Callable[..., Iterator[dict[str, object]]] = FUNCTIONS[case.partition("/")[0]]
    data: dict[str, object] = (
        cast(
            dict[str, object],
            decode_minizinc_value(json.loads((MODELS / case).read_text())),
        )
        if case.endswith(".json")
        else {}
    )
    # A data file can fix decision variables too. For b <-> p(x), fixing b to true
    # tests the posted constraint, while leaving it free tests both truth values.
    fixed: dict[str, object] = {
        key: data.pop(key) for key in data.keys() - signature(function).parameters
    }
    found: Iterator[dict[str, object]] = function(**data)
    if fixed:
        required: str = normalize_solution(fixed)
        found = (s for s in found if normalize_solution({key: s[key] for key in fixed}) == required)
    texts: list[str] = [normalize_solution(solution) for solution in found]
    if len(set(texts)) != len(texts):
        raise ValueError(f"{case}: brute force found a solution twice")
    return frozenset(texts)
