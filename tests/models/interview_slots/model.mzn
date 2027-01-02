% Interviews one after the other, each at some of the hours only. One without any length must still
% not be during another one if the rule is strict.
% Huub 100.1.0 accepted overlaps, found no answer or crashed.
include "disjunctive.mzn";
include "disjunctive_strict.mzn";
int: interviews;
array[1..interviews] of set of int: hours;
array[1..interviews] of int: length_of;
bool: strict;
array[1..interviews] of var int: start;
constraint forall(i in 1..interviews)(start[i] in hours[i]);
constraint if strict then disjunctive_strict(start, length_of)
  else disjunctive(start, length_of) endif;
solve satisfy;
