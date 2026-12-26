% Satisfaction with MiniZinc's float_search annotation.
var 0.0..2.0: x;
var 0.0..2.0: y;
constraint x + y >= 1.5;
solve :: float_search([x, y], 0.5, input_order, indomain_split) satisfy;
