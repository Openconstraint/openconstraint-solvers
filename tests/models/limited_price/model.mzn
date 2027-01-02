% The first rule that applies gives the price, which cannot be every one of these numbers.
% Choco 6.0.5 took a price that is not possible for any other price.
array[1..3] of int: rule_price;
set of int: possible;
array[1..2] of var bool: applies;
var possible: price;
constraint price = if applies[1] then rule_price[1]
  elseif applies[2] then rule_price[2] else rule_price[3] endif;
solve satisfy;
