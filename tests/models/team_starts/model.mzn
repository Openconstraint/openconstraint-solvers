% The tasks of a team start together. Are there ever more workers busy than there are?
% Huub 100.1.0 accepted too many. So did SCIP before time 0, and it crashed on a team with two
% tasks.
include "cumulative.mzn";
int: teams;
int: tasks;
array[1..teams] of set of int: hours;
array[1..tasks] of 1..teams: team;
array[1..tasks] of int: length_of;
array[1..tasks] of int: workers;
int: staff;
array[1..teams] of var int: start;
constraint forall(i in 1..teams)(start[i] in hours[i]);
constraint cumulative([start[team[i]] | i in 1..tasks], length_of, workers, staff);
solve satisfy;
