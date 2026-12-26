% In these functions MiniZinc cannot tell whether the price is needed. No price fits a weight of -3.
% With "price = w + 1" it would know the price, and accept them.
string: form;
var -3..4: weight;
predicate implies(var bool: a, var bool: b) = a -> b;
function var int: next_price(var int: w) =
  let { var 0..8: price; constraint price - w = 1; } in price;
predicate both(array[int] of var bool: a) = a[1] /\ a[2];
function var bool: dear(var int: w) :: promise_total =
  if form = "xorall" then
    xorall([w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3])
  elseif form = "iffall" then
    iffall([w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3])
  elseif form = "bool2int" then
    bool2int(w > 0) + bool2int(let { var 0..8: price; constraint price - w = 1; } in price > 3) = 2
  elseif form = "sum" then
    sum([w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3]) = 2
  elseif form = "count" then
    count([w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3], true) = 2
  elseif form = "predicate" then
    implies(w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3)
  elseif form = "predicate_array" then
    both([w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3])
  elseif form = "index" then
    [w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3][bool2int(w > 0) + 1]
  elseif form = "tuple" then
    (w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3).2
  elseif form = "concatenation" then
    forall([w > 0] ++ [let { var 0..8: price; constraint price - w = 1; } in price > 3])
  elseif form = "array1d" then
    forall(array1d(0..1, [w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3]))
  elseif form = "equal_arrays" then
    [w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3] = [true, true]
  elseif form = "order_of_arrays" then
    [w <= 0, let { var 0..8: price; constraint price - w = 1; } in price > 3] < [true, false]
  elseif form = "local_array" then
    let {
      array[1..2] of var bool: rule =
        [w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3];
    } in forall(rule)
  elseif form = "nested_local_array" then
    w < 4 /\ let {
      array[1..2] of var bool: rule =
        [w > 0, let { var 0..8: price; constraint price - w = 1; } in price > 3];
    } in forall(rule)
  elseif form = "branch" then
    if w > 0 then let { var 0..8: price; constraint price - w = 1; } in price > 3 else false endif
  elseif form = "function" then
    w > 0 /\ next_price(w) > 3
  elseif form = "function_bool2int" then
    w + bool2int(w > 0 /\ next_price(w) > 3) > 2
  else
    assert(false, "unknown form " ++ form)
  endif;
var bool: accepted;
constraint accepted <-> dear(weight);
solve satisfy;
