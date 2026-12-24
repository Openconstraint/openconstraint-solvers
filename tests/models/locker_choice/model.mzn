% Everybody may take a locker or go without one.
include "all_different.mzn";
include "all_equal.mzn";
include "nvalue.mzn";
int: people;
int: low;
int: high;
array[1..people] of var opt low..high: locker;
var 0..people: used;
var bool: nobody_shares;
var bool: all_share;
constraint nvalue(used, locker);
constraint nobody_shares <-> all_different(locker);
constraint all_share <-> all_equal(locker);
solve satisfy;
