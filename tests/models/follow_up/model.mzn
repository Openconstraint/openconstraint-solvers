% A check is due some hours after midnight, and again after twice as many. Each check and a
% delivery take an hour and share the staff. SCIP 10.1.1 did not end on the doubled start.
include "cumulative.mzn";
set of int: check_hours;
set of int: delivery_hours;
% Of the second check, the delivery and the first check.
array[1..3] of int: workers;
int: staff;
var check_hours: check;
var delivery_hours: delivery;
constraint cumulative([check + check, delivery, check], [1, 1, 1], workers, staff);
solve satisfy;
