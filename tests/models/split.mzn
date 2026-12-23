% The search splits domains with negative numbers, in both directions.
var -3..-1: x;
var -3..-1: y;
constraint x != y;
solve :: seq_search([
  int_search([x], input_order, indomain_split),
  int_search([y], input_order, indomain_reverse_split),
]) satisfy;
