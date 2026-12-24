% As power_lines, but calls go both ways and there is no station.
include "steiner.mzn";
include "weighted_spanning_tree.mzn";
int: villages;
array[int] of int: from_village;
array[int] of int: to_village;
array[int] of int: cable;
bool: all_villages;
bool: with_sizes;
int: lines = length(from_village);
array[1..villages] of var bool: has_phone;
array[1..lines] of var bool: built;
var int: total;
constraint if all_villages then
      forall(has_phone) /\
      if with_sizes then weighted_spanning_tree(villages, lines, from_village, to_village, cable, built, total)
      else weighted_spanning_tree(from_village, to_village, cable, built, total) endif
    else steiner(villages, lines, from_village, to_village, cable, has_phone, built, total) endif;
solve satisfy;
