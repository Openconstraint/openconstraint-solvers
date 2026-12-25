% Minimum pair distance in a non-uniform metric, including repeated sites.
include "gecode.mzn";
array[1..3,1..3] of int: distances;
bool: restricted;
array[1..3] of var 1..3: site;
var 0..4: closest;
constraint if restricted then
    gecode_minimum_distance(site, distances, closest, [|0,2,0|2,0,1|0,1,0|])
  else gecode_minimum_distance(site, distances, closest) endif
  :: gecode_decomposed_propagation;
solve :: int_search(site, afc_size_max, indomain_min) satisfy;
