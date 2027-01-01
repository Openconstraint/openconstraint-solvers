% Three jobs for two cranes, around midnight, which is hour 0. The last job should start early.
% SCIP did not look at the hours before 0, and proved a start that needs three cranes.
include "cumulative.mzn";
array[1..3] of var -5..5: start;
constraint cumulative(start, [2, 2, 2], [1, 1, 1], 2);
solve minimize max(start);
