% Lines go from a power station to all villages, or only to some of them. How much cable is needed?
include "steiner.mzn";
include "weighted_spanning_tree.mzn";
int: villages;
array[int] of int: from_village;
array[int] of int: to_village;
array[int] of int: cable;
bool: all_villages;
bool: with_sizes;
int: lines = length(from_village);
var 1..villages: station;
array[1..villages] of var bool: has_power;
array[1..lines] of var bool: built;
var int: total;
constraint if all_villages then
      forall(has_power) /\
      if with_sizes then
        d_weighted_spanning_tree(villages, lines, from_village, to_village, cable, station, built, total)
      else d_weighted_spanning_tree(from_village, to_village, cable, station, built, total) endif
    else dsteiner(villages, lines, from_village, to_village, cable, station, has_power, built, total) endif;
solve satisfy;
