% Distinct departure and arrival times with a minimum departure gap.
include "gecode.mzn";
array[int] of int: travel;
int: gap;
array[index_set(travel)] of var 0..3: departure;
constraint gecode_inter_distance(departure, gap) :: gecode_advanced_propagation;
constraint gecode_all_different_offset(travel, departure) :: gecode_full_propagation;
solve :: int_search(departure, action_min, indomain_min) satisfy;
