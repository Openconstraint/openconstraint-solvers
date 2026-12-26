% A rule that is negated in a condition first, and posted later. MiniZinc calculates it only once.
int: form;
var 1..5: weight;
var bool: waived;
function var bool: is_medium(var int: w) = (w > 1) > (w > 3);
function var bool: is_medium_total(var int: w) :: promise_total = (w > 3) < (w > 1);
function var bool: is_medium_number(var int: w) = bool2int(w > 1) > bool2int(w > 3);
function var bool: rule(var int: w) =
  if form = 1 then is_medium(w) elseif form = 2 then is_medium_total(w) else is_medium_number(w) endif;
constraint waived \/ not rule(weight);
constraint rule(weight);
solve satisfy;
