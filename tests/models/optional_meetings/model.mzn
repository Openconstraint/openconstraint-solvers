% As meeting_room, but not all meetings take place.
include "disjunctive_opt.mzn";
include "disjunctive_strict_opt.mzn";
int: meetings;
int: first_hour;
int: last_hour;
int: low_length;
int: high_length;
array[1..meetings] of var opt first_hour..last_hour: start;
array[1..meetings] of var low_length..high_length: length_of;
var bool: possible;
var bool: strict;
constraint possible <-> disjunctive(start, length_of);
constraint strict <-> disjunctive_strict(start, length_of);
solve satisfy;
