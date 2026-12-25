% Ties allow both permutations and either extremal index. Ranks start at zero.
include "gecode.mzn";
int: high;
array[1..2] of var 0..high: score;
array[0..1] of var 0..high: ordered;
array[1..2] of var 0..1: rank;
var 1..2: best;
var 1..2: worst;
array[1..2] of var bool: winner;
constraint gecode_sort_permutation(score, ordered, rank);
constraint gecode_arg_max_any(score, best);
constraint gecode_arg_min_any(score, worst);
constraint gecode_one_hot(winner, best);
solve :: int_search(score, afc_max, indomain_max) satisfy;
