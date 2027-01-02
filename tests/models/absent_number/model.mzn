% The counted number is in a gap of each domain, so it never occurs.
% Huub 100.1.0 kept the tests for it. A later fix makes it crash on them.
include "count_fn.mzn";
int: players;
set of int: numbers;
set of int: limits;
int: absent;
array [1..players] of var numbers: picks;
var limits: limit;
constraint count(picks ++ [limit], absent) <= limit;
solve satisfy;
