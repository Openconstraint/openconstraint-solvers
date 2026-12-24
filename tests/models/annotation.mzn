% Exactly 3 solutions. The annotation makes a solver search in two steps: x[1] first.
array[1..3] of var 0..1: x;
constraint sum(x) = 2;
solve :: int_search([x[1]], input_order, indomain_min) satisfy;
