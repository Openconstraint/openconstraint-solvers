% The price of a parcel comes from another function, in functions that promise a value.
int: lightest;
set of int: rejected;  % rules that must not hold
var lightest..4: weight;
array[1..6] of var bool: rule;
function var int: price(var int: w) = let { var 0..8: p; constraint p = abs(w) + 1; } in p;
function var int: return_price(var int: w) = 2 * price(w);
function var bool: with_weight(var int: w) :: promise_total = w + price(w) > 3;
function var bool: both_ways(var int: w) :: promise_total = return_price(w) - w > 5;
% The library function has a local variable too.
function var bool: by_volume(var int: w) :: promise_total = product([w, price(w), w]) > 8;
% No division by 0 is possible, so the rule is false for a weight of -1 or 1.
function var bool: shared(var int: w) :: promise_total = 12 div (price(w) - 2) > 4;
function var bool: two_parcels(var int: w) :: promise_total = sum(i in 1..2)(price(w - i)) > 6;
function var bool: with_fee(var int: w) :: promise_total = bool2int(w > 0) + price(w) > 3;
function var bool: holds(int: i, var int: w) =
  if i = 1 then with_weight(w)
  elseif i = 2 then both_ways(w)
  elseif i = 3 then by_volume(w)
  elseif i = 4 then shared(w)
  elseif i = 5 then two_parcels(w)
  else with_fee(w)
  endif;
constraint forall(i in index_set(rule))(
  if i in rejected then not holds(i, weight) /\ not rule[i] else rule[i] <-> holds(i, weight) endif
);
solve satisfy;
