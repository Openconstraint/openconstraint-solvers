% Say if one array is the sorted copy of the other, and if a list of places sorts it.
include "arg_sort.mzn";
include "sort.mzn";
int: first;
int: last;
int: low;
int: high;
array[first..last] of var low..high: x;
array[first..last] of var low..high: y;
array[1..last - first + 1] of var first..last: place;
var bool: is_sorted;
var bool: is_ranking;
constraint is_sorted <-> sort(x, y);
constraint is_ranking <-> arg_sort(x, place);
constraint is_sorted \/ is_ranking;
solve satisfy;
