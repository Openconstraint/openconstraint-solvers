% Choose the days to work, with a minimum and maximum number in every window of consecutive days.
include "sliding_sum.mzn";
int: days;
int: workdays;
int: window;
int: least;
int: most;
array[1..days] of var 0..1: work;
constraint sum(work) = workdays;
constraint sliding_sum(least, most, window, work);
solve satisfy;
