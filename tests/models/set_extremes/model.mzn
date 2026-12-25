% A nonempty subset of sparse signed values has a first and a last element.
set of int: choices;
var set of choices: chosen;
var choices: first;
var choices: last;
var 0..card(choices): size;
constraint size = card(chosen);
constraint size >= 1;
constraint first = min(chosen);
constraint last = max(chosen);
solve :: set_search([chosen], first_fail, indomain_min) satisfy;
