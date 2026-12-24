% Meetings in one room. A meeting without any length can be at any time, or not during another one.
include "disjunctive.mzn";
include "disjunctive_strict.mzn";
int: meetings;
int: first_hour;
int: last_hour;
int: low_length;
int: high_length;
array[1..meetings] of var first_hour..last_hour: start;
array[1..meetings] of var low_length..high_length: length_of;
var bool: possible;
var bool: strict;
constraint possible <-> disjunctive(start, length_of);
constraint strict <-> disjunctive_strict(start, length_of);
solve satisfy;
