% The enable signal guards a clause, a parity bit and an exact count.
include "count_eq.mzn";
int: required;
array[1..3] of var bool: bit;
var bool: enable;
var bool: parity;
var bool: carry;
var bool: selected;
constraint enable -> (bit[1] \/ not bit[2] \/ not bit[3]);
constraint enable -> (bit[1] xor bit[2]);
constraint enable -> count_eq(bit, true, required);
constraint parity <-> (bit[1] xor bit[2] xor bit[3]);
constraint carry <-> ((bit[1] /\ bit[2]) \/ (bit[2] /\ bit[3]) \/ (bit[1] /\ bit[3]));
constraint selected = if bit[1] then bit[2] else bit[3] endif;
solve satisfy;
