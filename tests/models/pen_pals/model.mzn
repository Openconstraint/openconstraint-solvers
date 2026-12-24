% Two clubs write letters. People can also write to somebody outside the clubs, but who gets a
% letter from the other club must write back.
include "inverse_in_range.mzn";
int: first_a;
int: last_a;
int: first_b;
int: last_b;
int: margin;
array[first_a..last_a] of var first_b - margin..last_b + margin: writes_to;
array[first_b..last_b] of var first_a - margin..last_a + margin: answers;
var bool: polite;
constraint polite <-> inverse_in_range(writes_to, answers);
solve satisfy;
