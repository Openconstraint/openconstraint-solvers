% An alert for a total price that is at most, below or above a limit. The search decides it first.
% The prices are not exact in binary, so rounding can put a total that is equal to the limit on
% paper just beside it. Gecode must not lose such a total, because it is neither above nor at most
% the limit. Patches for the bounds of Gecode 6.6.3 can cause this.
int: most;
array[int] of float: price;
float: limit;
string: rule;
array[index_set(price)] of var 0..most: count;
var bool: alert;
constraint
  if rule == "at most" then alert <-> sum(i in index_set(price))(price[i] * count[i]) <= limit
  elseif rule == "below" then alert <-> sum(i in index_set(price))(price[i] * count[i]) < limit
  else alert <-> sum(i in index_set(price))(price[i] * count[i]) > limit
  endif;
solve :: seq_search([
  bool_search([alert], input_order, indomain_min),
  int_search(count, input_order, indomain_min)
]) satisfy;
