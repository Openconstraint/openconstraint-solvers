% A constant in a negated xor or equivalence. The predicate has a body, so its context matters.
bool: swap;
array[1..2] of var opt 1..2: glove;
predicate fits(var opt int: a, var opt int: b) = absent(a) \/ absent(b) \/ deopt(a) = deopt(b);
constraint not (swap xor fits(glove[1], glove[2]));
constraint not (not swap <-> glove[1] ~= glove[2]);
solve satisfy;
