% Every semester has a set of courses. Course 1 is needed for course 2, course 2 for course 3 and
% so on. Below, they also may not start in the same semester.
include "seq_precede_chain.mzn";
include "value_precede.mzn";
include "value_precede_chain.mzn";
int: semesters;
int: courses;
array[int] of int: order;
string: rule;
array[1..semesters] of var set of 1..courses: plan;
constraint if rule = "pair" then value_precede(order[1], order[2], plan)
    elseif rule = "chain" then value_precede_chain(order, plan)
    else seq_precede_chain(plan) endif;
solve satisfy;
