% https://github.com/nfzhou/fzn_picat/issues/4: Picat SAT said "unsatisfiable". B must be 0.
include "globals.mzn";
var 0..1: B;
constraint cumulative([3,2,2,3],[1,1,1,B],[2,1,1,2],2);
solve satisfy;
