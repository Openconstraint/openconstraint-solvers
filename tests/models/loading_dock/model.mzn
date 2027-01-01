% Three loads share a dock with four workers, and each takes two hours. The dock opens five hours
% after the first decision. SCIP 10.1.1 proved that a smaller profit is the best one.
include "cumulative.mzn";
var 3..4: first;
var {-5, -3, -1, 0}: second;
var 0..4: third;
array[1..3] of var 0..20: start;
constraint start = [second + 5, first + 5, third + 5];
constraint cumulative(start, [2, 2, 2], [2, 3, 2], 4);
solve maximize 3 * second + 3 * third - first;
