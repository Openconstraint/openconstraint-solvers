% On which days is everybody free? MiniZinc calculates this without a solver. For these calendars,
% MiniZinc 2.11.1 added the same days to its answer until it ran out of memory.
int: days;
array[int] of set of int: free;
var 1..days: day;
constraint day in array_intersect(free);
solve satisfy;
