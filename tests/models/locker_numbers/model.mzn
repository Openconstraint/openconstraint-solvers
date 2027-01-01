% Everyone gets a different locker, and likes only some of them, which leaves gaps in the domains.
% Huub 100.1.0 repeated lockers, and lost solutions when it used domain propagation.
include "all_different.mzn";
int: people;
array[1..people] of set of int: liked;
bool: by_domain;
array[1..people] of var int: locker;
constraint forall(i in 1..people)(locker[i] in liked[i]);
constraint if by_domain then all_different(locker) :: domain else all_different(locker) endif;
solve satisfy;
