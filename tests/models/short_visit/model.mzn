% Two visits that may take no time at all. Each can then be during another one, which ends at 2.
% Choco 6.0.5 proved that the first one starts at 0, and the second one at 2.
include "disjunctive.mzn";
var 0..1: late_start;
var 0..2: late_length;
var 1..2: early_start;
var 0..2: early_length;
constraint disjunctive([0, late_start], [2, late_length]);
constraint disjunctive([0, early_start], [2, early_length]);
solve maximize late_start - early_start;
