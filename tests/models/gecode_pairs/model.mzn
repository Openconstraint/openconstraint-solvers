% Each pair has two distinct members. Identical pairs are forbidden.
include "gecode.mzn";
int: people;
array[1..2] of var set of 1..people: team;
array[1..2] of var 1..people: first_pair;
constraint gecode_at_most_one_intersection(team, 2);
constraint gecode_sorted_set(first_pair, team[1]);
solve :: int_search(first_pair, action_max, indomain_min) satisfy;
