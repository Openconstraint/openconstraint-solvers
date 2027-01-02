% Two jobs start together. One needs some people, and the other one needs the whole crew.
% Choco 6.0.5 did not notice that this is impossible, and then stopped at its own check.
include "cumulative.mzn";
int: latest;
int: biggest_crew;
int: people;
var 0..latest: start;
var 0..biggest_crew: crew;
constraint cumulative([start, start], [2, 1], [people, crew], crew);
solve :: int_search([start, crew], input_order, indomain_min) satisfy;
