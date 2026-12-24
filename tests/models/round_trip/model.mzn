% Every town has a next one, and together they make one round trip. A town can be left out if it is
% its own next town.
include "circuit.mzn";
include "subcircuit.mzn";
int: first;
int: last;
int: low;
int: high;
bool: all_towns;
array[first..last] of var low..high: next_town;
constraint if all_towns then circuit(next_town) else subcircuit(next_town) endif;
solve satisfy;
