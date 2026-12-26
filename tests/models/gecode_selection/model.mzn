% Compare the intersection of selected groups with their disjoint union.
include "gecode.mzn";
array[1..3] of set of int: groups;
string: rule;
var set of 1..3: selected;
var set of 1..3: members;
constraint card(selected) > 0;
constraint if rule = "partition" then
    gecode_array_set_element_partition(selected, groups, members)
  elseif rule = "bounded" then
    gecode_array_set_element_intersect_in(selected, groups, members, 1..3)
  else gecode_array_set_element_intersect(selected, groups, members) endif;
solve :: set_search([selected], input_order, indomain_min) satisfy;
