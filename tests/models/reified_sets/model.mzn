% Reified set global constraints.
% Without our patch, MiniZinc 2.11.1 refuses reified all_disjoint and partition_set with Gecode
% and CP-SAT unless disjoint.mzn is included separately.
include "all_disjoint.mzn";
include "all_equal.mzn";
include "alldifferent.mzn";
include "partition_set.mzn";
int: items;
bool: check_partition;
array[1..2] of var set of 1..items: group;
var bool: disjoint_all;
var bool: distinct_groups;
var bool: equal_groups;
var bool: is_partition;
constraint distinct_groups <-> alldifferent(group);
constraint equal_groups <-> all_equal(group);
constraint if check_partition then
    (disjoint_all <-> all_disjoint(group)) /\
    (is_partition <-> partition_set(group, 1..items))
  else
    disjoint_all = false /\ is_partition = false
  endif;
solve satisfy;
