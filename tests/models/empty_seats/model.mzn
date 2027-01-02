% Two seats, which are taken (1) or empty (0), and the number of empty ones, which is at most 1. The
% coefficients make Picat SAT fix that number in the last step of its search. It stopped at -5.
include "count_fn.mzn";
var 0..1: empty;
var 0..1: first;
var 0..1: second;
var 0..1: extra;
constraint count([second, first], 0) = empty;
solve minimize -2 * empty - 2 * first - second - 2 * extra;
