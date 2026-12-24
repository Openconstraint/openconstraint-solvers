% As shirt_order, but people order any number of different sizes.
include "global_cardinality.mzn";
include "global_cardinality_closed.mzn";
int: people;
int: low;
int: high;
array[int] of int: listed;
array[index_set(listed)] of int: least;
array[index_set(listed)] of int: most;
array[1..people] of var set of low..high: sizes;
array[index_set(listed)] of var 0..people: orders;
var bool: all_listed;
var bool: within_limits;
var bool: accepted;
constraint global_cardinality(sizes, listed, orders);
constraint all_listed <-> global_cardinality_closed(sizes, listed, orders);
constraint within_limits <-> global_cardinality(sizes, listed, least, most);
constraint accepted <-> global_cardinality_closed(sizes, listed, least, most);
solve satisfy;
