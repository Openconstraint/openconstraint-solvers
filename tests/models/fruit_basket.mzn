% Buy fruits of several kinds within a budget. Also list every fruit of these kinds.
include "range.mzn";
include "roots.mzn";
include "sum_set.mzn";
array[int] of int: kind;
array[index_set(kind)] of int: price;
int: fruits;
int: different;
int: budget;
var set of index_set(kind): chosen;
var set of 1..max(kind): kinds;
var set of index_set(kind): matching;
var 0..budget: cost;
constraint card(chosen) = fruits /\ card(kinds) = different;
constraint range(kind, chosen, kinds);
constraint roots(kind, matching, kinds);
constraint sum_set([i | i in index_set(kind)], price, chosen, cost);
solve satisfy;
