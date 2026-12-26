% Signed products, Euclidean residues and the zero divisor case.
include "gecode.mzn";
int: bound;
bool: multiple;
var -bound..bound: a;
var -bound..bound: b;
var 0..bound: common;
var -bound*bound..bound*bound: area;
var 0..2: residue;
var 0..bound: remainder;
constraint gecode_gcd(a, b, common);
constraint gecode_product([a, b], area);
constraint gecode_product_mod([a, b], 3, residue);
constraint if multiple then gecode_divides(a, b) endif;
constraint gecode_product_mod([a, b], common + 1, remainder);
solve :: int_search([a,b], afc_min, indomain_min) satisfy;
