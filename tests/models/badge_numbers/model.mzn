% Only blank badges can repeat. Groups can have at most one badge number in common.
include "all_different_except.mzn";
include "at_least.mzn";
include "at_most.mzn";
include "at_most1.mzn";
int: people;
array[1..people] of var 0..2: badge;
var bool: valid;
var bool: at_most_one_kind;
constraint valid <-> alldifferent_except(badge, {0});
constraint atleast(1, badge, 0);
constraint atmost(2, badge, 0);
constraint at_most_one_kind <-> atmost1([array2set(badge), {1,2}]);
solve satisfy;
