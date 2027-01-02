% A visit that may take no time at all. It can then be during another one.
% Choco 6.0.5 proved that it starts at 0.
include "disjunctive.mzn";
var 0..1: start;
var 0..2: length_of_visit;
constraint disjunctive([0, start], [2, length_of_visit]);
solve maximize start;
