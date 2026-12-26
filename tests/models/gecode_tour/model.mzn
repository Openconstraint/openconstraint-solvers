% Price each leg of an asymmetric tour or only the complete tour.
include "gecode.mzn";
array[1..3,1..3] of int: price;
bool: itemised;
array[1..3] of var 1..3: successor;
array[1..3] of var 0..9: leg;
var 0..27: total;
constraint if itemised then circuit_cost_array(array1d(price), successor, leg, total)
  else circuit_cost(array1d(price), successor, total) /\ leg = [0,0,0] endif;
solve :: int_search(successor, action_size_min, indomain_max) satisfy;
