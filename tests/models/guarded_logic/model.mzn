% A single guard activates a conjunction, a reverse implication and a linear inequality.
array[1..3] of var bool: bit;
var bool: enabled;
var bool: clause_ok;
var bool: all_on;
var bool: any_on;
int: limit;
constraint clause_ok <-> clause([bit[1],bit[3]], [bit[2]]);
constraint all_on <-> forall(bit);
constraint any_on <-> exists(bit);
constraint enabled -> (clause_ok /\ (bit[1] <- bit[3]) /\
                        2 * bool2int(bit[2]) - bool2int(bit[1]) <= limit);
solve :: seq_search([bool_search([enabled], input_order, indomain_max),
                     bool_search(bit, first_fail, indomain_min)]) satisfy;
