% Reified set global constraints.
% Gecode 6.6.3 and CP-SAT 9.15 fail to flatten reified all_disjoint and partition_set when
% disjoint.mzn is not included separately, because fzn_disjoint has no reified form in scope.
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
