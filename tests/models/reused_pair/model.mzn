% A constraint on one component requires the whole pair to be defined.
bool: as_array;
bool: exact;
var 1..3: x;
var bool: b;
function array[int] of var int: numbers(var int: v) =
  let {
    array[1..2] of var 1..4: y;
    constraint y[1] = v;
    constraint y[2] = v + 1;
  } in y;
function tuple(var int, var int): pair(var int: v) =
  let {
    tuple(var 1..4, var 1..4): y;
    constraint y.1 = v;
    constraint y.2 = v + 1;
  } in y;
constraint
  if exact then
    (if as_array then numbers(x)[1] else pair(x).1 endif) = 2
  else
    (if as_array then numbers(x)[1] else pair(x).1 endif) <= 2
  endif;
constraint b <-> (if as_array then numbers(x)[2] else pair(x).2 endif) = 3;
solve satisfy;
