% Everybody gives one gift and gets one gift. Two people already got theirs, from two others.
include "inverse_fn.mzn";
int: first_giver;
int: first_getter;
int: people;
set of int: Giver = first_giver..first_giver + people - 1;
set of int: Getter = first_getter..first_getter + people - 1;
array[Giver] of var Getter: gives_to;
array[Getter] of var Giver: gets_from;
var bool: wanted;
constraint gets_from = inverse(gives_to);
constraint wanted <-> gets_from[first_getter] < gets_from[first_getter + 1];
solve satisfy;
