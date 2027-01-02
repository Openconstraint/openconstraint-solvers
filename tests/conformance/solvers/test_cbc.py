"""Our patch for the time limit of CBC."""

import checkers
import pytest
from harness import SolveWith

from ocs.internal.minizinc.runner import Result


# CBC took "out of time" for "infeasible" in one step of pre-processing, see components/cbc/patches.
# That step ends about 13% later than it starts. These limits are 7% apart, so that one of them ends
# in it, even on a machine four times slower than ours. They go to CBC itself: MiniZinc's own
# limit includes the time to flatten the model, which varies too much.
@pytest.mark.parametrize("seconds", [round(0.35 * 1.07**i, 2) for i in range(22)])
def test_cbc_stopped_in_preprocessing(solve_with: SolveWith, seconds: float) -> None:
    solver_result: Result = solve_with("cbc", "golomb/model.mzn", "--cbcArgs", f"-sec {seconds}")
    assert all(map(checkers.is_valid_golomb_ruler, solver_result.solutions))
    assert solver_result.status == (None if solver_result.solutions else "UNKNOWN")
    assert (solver_result.errors, solver_result.exit_code) == ([], 0)
