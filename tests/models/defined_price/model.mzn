% A constraint gives each local variable here its value, so MiniZinc must accept them in every
% context. No price fits a weight of -3, and nothing can be divided by a weight of 0.
bool: special;
var -3..4: weight;
var bool: insured;
array[1..6] of var bool: accepted;
function var int: next_price(var int: w) =
  let { var 0..8: price; constraint price = w + 1; } in price;
function var bool: dear(var int: w) :: promise_total =
  w + 3 * bool2int(w > 0 /\ next_price(w) > 3) > 4;
function var bool: costly(var int: w) =
  let { var 0..8: price; constraint w + 1 = price; constraint price != 1; } in price > 3;
function var bool: taxed(var int: w) =
  let { var int: total; var int: tax; constraint total = 2 * tax; constraint tax = w + 1; } in
  total > 5;
function var bool: shared(var int: w) =
  let { var int: each; constraint each = 6 div w; } in each > 2;
function var int: discount(var int: w) =
  let { var 0..1: heavy; constraint heavy = bool2int(w > 3); } in 1 - heavy;
% No other function compares w with 1. MiniZinc would use that comparison again.
function var bool: unusual(var int: w) =
  let { var bool: odd; constraint odd <-> (w > -2) > (w > 1); } in odd;
constraint accepted[1] <-> dear(weight);
constraint accepted[2] <-> not costly(weight);
constraint accepted[3] <-> taxed(weight);
constraint accepted[4] <-> shared(weight);
constraint discount(weight) <= 0 -> accepted[5];
constraint insured \/ not unusual(weight);
constraint if special then unusual(weight) else accepted[6] <-> unusual(weight) endif;
constraint special -> accepted[6];
solve satisfy;
