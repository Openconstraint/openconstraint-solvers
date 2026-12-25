% The price of a parcel is a local variable inside operators, in functions that promise a value.
int: lightest;
set of int: rejected;  % rules that must not hold
var lightest..4: weight;
var bool: heavy;
var bool: cheap;
var bool: rounded;
var bool: costly;
var bool: exact;
array[1..15] of var bool: rule;
function var bool: is_heavy(var int: w) :: promise_total =
  w > 0 /\ let { var 0..8: price; constraint price = w + 1; } in price > 3;
function var bool: is_cheap(var int: w) :: promise_total =
  w <= 0 \/ let { var 0..8: price; constraint price = 2 * w; } in price < 5;
function var bool: is_rounded(var int: w) :: promise_total =
  w > 0 -> (w < 4 /\ let { var 0..8: price; constraint price = w + 2; } in price mod 2 = 0);
function var bool: is_costly(var int: w) :: promise_total =
  w + (let { var 0..8: price; constraint price = abs(w) + 1; } in price) > 3;
function var bool: is_exact(var int: w) :: promise_total =
  (w > 1) <-> let { var 0..8: price; constraint price = abs(w); } in price > 2;
constraint heavy <-> is_heavy(weight);
constraint cheap <-> is_cheap(weight);
constraint rounded <-> is_rounded(weight);
constraint costly <-> is_costly(weight);
constraint exact <-> is_exact(weight);

% More ways to say that a price matters only if the operands before it do not decide the value.
% No price fits a weight of -3 or -2, or of 4 where it is 3 - w.
function var bool: all_of(var int: w) :: promise_total =
  forall([w > 0, let { var 0..8: price; constraint price = w + 1; } in price > 3]);
function var bool: all_in_loop(var int: w) :: promise_total =
  forall(i in 1..2)(
    if i = 1 then w > 0 else let { var 0..8: price; constraint price = w + 1; } in price > 3 endif
  );
function var bool: all_four(var int: w) :: promise_total =
  forall([
    w > 0, let { var 0..8: price; constraint price = w + 1; } in price > 2,
    w < 4, let { var 0..8: price; constraint price = 3 - w; } in price < 2,
  ]);
function var bool: all_in_grid(var int: w) :: promise_total =
  forall([| w > 0, w < 4 | true, let { var 0..8: price; constraint price = 3 - w; } in price > 0 |]);
function var bool: all_if(var int: w) :: promise_total =
  forall(i in 1..2 where w > i)(let { var 0..8: price; constraint price = w - i; } in price < 3);
function var bool: any_of(var int: w) :: promise_total =
  exists([w <= 0, let { var 0..8: price; constraint price = w + 1; } in price > 3]);
function var bool: any_in_loop(var int: w) :: promise_total =
  exists(i in 1..2)(
    if i = 1 then w <= 0 else let { var 0..8: price; constraint price = w + 1; } in price > 3 endif
  );
function var bool: any_nested(var int: w) :: promise_total =
  forall([w > 0, exists([w > 3, let { var 0..8: price; constraint price = 3 - w; } in price > 1])]);
function var bool: positive_clause(var int: w) :: promise_total =
  clause([w <= 0, let { var 0..8: price; constraint price = w + 1; } in price > 3], []);
function var bool: mixed_clause(var int: w) :: promise_total =
  clause([w <= 0], [w < 4, let { var 0..8: price; constraint price = 3 - w; } in price > 1]);
function var bool: clause_in_loop(var int: w) :: promise_total =
  clause(
    [w <= -i | i in 0..1],
    [let { var 0..8: price; constraint price = w + i; } in price > 3 | i in 0..1]
  );
function var bool: less(var int: w) :: promise_total =
  (w <= 0) < let { var 0..8: price; constraint price = w + 1; } in price > 3;
function var bool: at_most(var int: w) :: promise_total =
  (w > 0) <= let { var 0..8: price; constraint price = w + 1; } in price > 3;
function var bool: greater(var int: w) :: promise_total =
  (w > 0) > let { var 0..8: price; constraint price = w + 1; } in price > 3;
function var bool: at_least(var int: w) :: promise_total =
  (w <= 0) >= let { var 0..8: price; constraint price = w + 1; } in price > 3;
function var bool: holds(int: i, var int: w) =
  if i = 1 then all_of(w)
  elseif i = 2 then all_in_loop(w)
  elseif i = 3 then all_four(w)
  elseif i = 4 then all_in_grid(w)
  elseif i = 5 then all_if(w)
  elseif i = 6 then any_of(w)
  elseif i = 7 then any_in_loop(w)
  elseif i = 8 then any_nested(w)
  elseif i = 9 then positive_clause(w)
  elseif i = 10 then mixed_clause(w)
  elseif i = 11 then clause_in_loop(w)
  elseif i = 12 then less(w)
  elseif i = 13 then at_most(w)
  elseif i = 14 then greater(w)
  else at_least(w)
  endif;
constraint forall(i in index_set(rule))(
  if i in rejected then not holds(i, weight) /\ not rule[i] else rule[i] <-> holds(i, weight) endif
);
solve satisfy;
