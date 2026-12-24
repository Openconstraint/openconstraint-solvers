% As whiteboard, with a photo after each way to change the numbers.
include "write.mzn";
include "writes.mzn";
include "writes_seq.mzn";
int: first;
int: last;
int: changes;
int: low;
int: high;
array[first..last] of var low..high: before;
array[1..changes] of var first..last: place;
array[1..changes] of var low..high: number;
array[first..last] of var low..high: first_only;
array[first..last] of var low..high: all_at_once;
array[first..last] of var low..high: one_by_one;
constraint first_only = write(before, place[1], number[1]);
constraint all_at_once = writes(before, place, number);
constraint one_by_one = writes_seq(before, place, number);
solve satisfy;
