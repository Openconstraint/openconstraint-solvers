% An abstention makes the parity and clause tests weak. The vote count skips it.
int: voters;
bool: parity;
array[1..voters] of var opt bool: vote;
var bool: unanimous;
var bool: supported;
var bool: odd;
var bool: even;
var bool: allowed;
var 0..voters: votes;
constraint unanimous <-> forall(vote);
constraint supported <-> exists(vote);
constraint if parity then
    (odd <-> xorall(vote)) /\ (even <-> iffall(vote))
  else not odd /\ not even endif;
constraint allowed <-> clause([vote[1]], [vote[2]]);
constraint votes = count(vote);
solve :: bool_search(vote, input_order, indomain_max, complete) satisfy;
