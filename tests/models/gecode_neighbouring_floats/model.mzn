% Is twice a price below the float after 2.0? The price is one of five neighbouring floats at 1.0,
% and `negative` mirrors the model below zero. Gecode counts two neighbouring floats as assigned,
% and fzn-gecode prints the one nearer to zero, so the answer must be right for that one. A patch
% compared the other one: it answered "no" for a price of 1.0, and both "no" and "yes" if the search
% decided the answer first. The price farthest from zero is never printed. Only for Gecode: the
% prices differ by far less than the tolerances of the MIP solvers.
bool: negative;
bool: decide_first;
set of float: prices =
  if negative then -1.0000000000000004..-0.9999999999999998
  else 0.9999999999999998..1.0000000000000004
  endif;
var prices: price;
var bool: within;
constraint
  if negative then within <-> 2.0 * price > -2.0000000000000004
  else within <-> 2.0 * price < 2.0000000000000004
  endif;
ann: decide = bool_search([within], input_order, indomain_max);
ann: choose = float_search([price], 0.0, input_order, indomain_split);
solve :: seq_search(if decide_first then [decide, choose] else [choose, decide] endif) satisfy;
