% The number of votes for the favourite must match a given number.
include "at_least.mzn";
include "at_most.mzn";
include "count_eq.mzn";
include "count_geq.mzn";
include "count_gt.mzn";
include "count_leq.mzn";
include "count_lt.mzn";
include "count_neq.mzn";
include "exactly.mzn";
int: voters;
int: low;
int: high;
int: favourite;
int: number;
string: rule;
array[1..voters] of var low..high: vote;
constraint if rule = "=" then count_eq(vote, favourite, number)
    elseif rule = "!=" then count_neq(vote, favourite, number)
    elseif rule = "<" then count_lt(vote, favourite, number)
    elseif rule = "<=" then count_leq(vote, favourite, number)
    elseif rule = ">" then count_gt(vote, favourite, number)
    elseif rule = ">=" then count_geq(vote, favourite, number)
    elseif rule = "at least" then at_least(number, vote, favourite)
    elseif rule = "at most" then at_most(number, vote, favourite)
    else exactly(number, vote, favourite) endif;
solve satisfy;
