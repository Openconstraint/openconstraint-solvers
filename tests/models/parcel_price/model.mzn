% The price of a parcel is a local variable inside operators, in functions that promise a value.
int: lightest;
var lightest..4: weight;
var bool: heavy;
var bool: cheap;
var bool: rounded;
var bool: costly;
var bool: exact;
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
solve satisfy;
