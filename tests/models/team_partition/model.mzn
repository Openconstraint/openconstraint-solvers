% Split people into nonempty teams. Number teams in order of first appearance.
% This counts each partition once.
include "nvalue.mzn";
include "value_precede_chain.mzn";
int: people;
int: teams;
array[1..people] of var 1..teams: team;
constraint nvalue(teams, team);
constraint value_precede_chain([i | i in 1..teams], team);
solve satisfy;
