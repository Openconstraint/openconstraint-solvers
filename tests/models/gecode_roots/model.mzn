% The cube root rounds down even for a negative non-cube.
include "gecode.mzn";
int: degree;
var -9..9: number;
var -4..4: root;
constraint gecode_nroot(number, degree, root);
solve :: int_search([number,root], afc_size_min, indomain_min) satisfy;
