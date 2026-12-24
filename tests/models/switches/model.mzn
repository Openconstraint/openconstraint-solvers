% A signed clause and an odd parity check share three switches.
int: active;
array[1..3] of var bool: on;
constraint sum(on) <= active;
var bool: enabled;
var bool: odd;
var bool: allowed;
var bool: same;
constraint allowed <-> (on[1] \/ not on[2] \/ on[3]);
constraint odd <-> xorall(on);
constraint same <-> (on[1] <-> on[2]);
constraint enabled -> (allowed /\ (on[3] -> not on[1]));
solve satisfy;
