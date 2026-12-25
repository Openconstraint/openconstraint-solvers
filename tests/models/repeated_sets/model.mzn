% Both operations must use the same membership variables for t.
bool: use_union;
int: shared;
int: size;
var set of 1..2: s;
var set of 1..2: t;
constraint card(t intersect s) = shared;
constraint card(if use_union then t union t else t intersect t endif) = size;
solve satisfy;
