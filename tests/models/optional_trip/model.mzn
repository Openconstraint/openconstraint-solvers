% As round_trip, but a town that is left out has no next town.
include "circuit_opt.mzn";
int: first;
int: last;
int: high;
array[first..last] of var opt first..high: next_town;
constraint circuit(next_town);
solve satisfy;
