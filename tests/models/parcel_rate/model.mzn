% The rate depends on a product or on a local variable in another function.
string: form;
var 1..4: weight;
var bool: charged;

function var int: add_fees(int: n, var int: w) =
  if n = 0 then w
  else let { var 0..8: p; constraint p - w = 1; } in add_fees(n - 1, p)
  endif;
function tuple(var int, var int): quote(var int: w) =
  let { var 0..8: p; constraint p - w = 1; } in (p, w);
function var opt int: offer(var int: w) =
  let { var 0..8: p; constraint p - w = 1; } in p;

function var bool: by_volume(var int: w) :: promise_total = w + product([w, 2, 1]) > 4;
function var bool: with_fees(var int: w) :: promise_total = w + add_fees(2, w) > 6;
function var bool: by_quote(var int: w) :: promise_total = w + quote(w).1 > 5;
function var bool: by_offer(var int: w) :: promise_total = w + deopt(offer(w)) > 5;

constraint
  if form = "product" then charged -> by_volume(weight)
  elseif form = "recursive" then charged <-> with_fees(weight)
  elseif form = "tuple" then charged <-> by_quote(weight)
  elseif form = "optional" then charged <-> by_offer(weight)
  else assert(false, "unknown form " ++ form)
  endif;
solve satisfy;
