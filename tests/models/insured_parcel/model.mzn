% A rule that is implied first and a condition later. MiniZinc must not reuse a price that is free.
int: form;
int: lightest;
bool: unsigned;  % the parcel must not be signed for
var lightest..4: weight;
var bool: insured;
var bool: signed;
type Box = tuple(var int);
tuple(var int): box :: no_output = (weight,);
function var bool: costly(var int: w) :: promise_total =
  w + (let { var 0..8: price; constraint price = abs(w) + 1; } in price) > 3;
function var bool: dear(var int: w) :: promise_total =
  w > 0 /\ let { var 0..8: price; constraint price = w + 1; } in price > 3;
function var int: costly_parcels(var int: w) = bool2int(costly(w));
function var int: heavy_parcels(var int: w) = bool2int(w + abs(w) > 2);
function var bool: '<'(Box: a, Box: b) :: promise_total =
  a.1 + (let { var 0..8: price; constraint price = abs(b.1) + 1; } in price) > 3;
% This function promises nothing, and MiniZinc cannot tell the price from the constraint. So it must
% refuse the second use.
function var bool: unpromised(var int: w) =
  let { var 0..8: price; constraint price - abs(w) = 1; } in w + price > 3;
constraint
  if form = 1 then (insured -> costly(weight)) /\ (costly(weight) -> signed)
  elseif form = 2 then (insured -> dear(weight)) /\ (dear(weight) -> signed)
  elseif form = 3 then
    (insured -> costly_parcels(weight) >= 1) /\ (costly_parcels(weight) <= 0 \/ signed)
  elseif form = 4 then
    (insured -> heavy_parcels(weight) >= 1) /\ (heavy_parcels(weight) <= 0 \/ signed)
  elseif form = 5 then (insured -> box < box) /\ (signed \/ (signed <-> box < box))
  else (insured -> unpromised(weight)) /\ (unpromised(weight) -> signed)
  endif;
constraint unsigned -> not signed;
solve satisfy;
