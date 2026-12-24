% Equal digits open the lock. The second key also allows 1 followed by 2.
include "mdd.mzn";
include "mdd_nondet.mzn";
include "cost_mdd.mzn";
string: key;
array[1..2] of var 1..2: digit;
var bool: opens;
var -3..5: cost;
constraint if key = "toll" then
    opens /\ cost_mdd(digit, 3, [1,2,2], 4, [1,1,2,3], [{1},{2},{1},{2}],
                     [2,3,-3,1], [2,3,0,0], cost)
  elseif key = "spare" then
    cost = 0 /\ (opens <-> mdd_nondet(digit, 3, [1,2,2], 4, [1,1,2,3],
                                       [{1},{1,2},{1},{2}], [2,3,0,0]))
  else
    cost = 0 /\ (opens <-> mdd(digit, 3, [1,2,2], 4, [1,1,2,3],
                                [{1},{2},{1},{2}], [2,3,0,0]))
  endif;
solve satisfy;
