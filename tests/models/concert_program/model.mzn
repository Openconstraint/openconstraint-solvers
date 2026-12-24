% Put different acts in some of the slots and leave the others empty (0), with a limit
% on the acts in every window of slots. Act 2 needs act 1 first.
include "all_different.mzn";
include "among.mzn";
include "sliding_among.mzn";
include "value_precede.mzn";
int: slots;
int: acts;
int: booked;
int: window;
int: most;
array[1..slots] of var 0..acts: slot;
constraint all_different(slot, {0});
constraint among(booked, slot, 1..acts);
constraint sliding_among(0, most, window, slot, 1..acts);
constraint value_precede(1, 2, slot);
solve satisfy;
