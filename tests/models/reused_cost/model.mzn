% Equal calls have one value, also if the function has a free variable. MiniZinc calculates these
% calls twice, and must not choose the units twice.
int: form;
int: highest;
var 0..60: total;
var bool: limited;
var bool: cheap;
function var int: cost(int: product) =
  let { var 0..5: units } in 10 * units + 3 * bool2int(units > 2);
function var int: share(int: product) =
  let { var 0..5: units } in 12 div units + bool2int(units > 3);
% MiniZinc accepts this variable in every context. The price is undefined without units.
function var int: price(int: product) =
  let { var 0..5: units :: promise_total } in 12 div units + bool2int(units > 3);
constraint
  if form = 1 then cost(1) >= 31 /\ total = cost(1) /\ (cheap <-> cost(1) <= 40)
  elseif form = 2 then share(1) >= 4 /\ (cheap <-> share(1) <= 5) /\ total = share(1)
  else (limited -> price(1) >= 6) /\ (cheap <-> price(1) >= 5) /\ total = 0
  endif;
constraint form < 3 -> not limited;
constraint total <= highest;
solve satisfy;
