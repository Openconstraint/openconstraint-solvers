% As in MiniZinc's tuple_var_ite, the branch and the later condition share one choice.
int: parity;
var bool: use_choice;
var tuple(10..12, bool): selected;
function var tuple(10..12, bool): choice() =
  let { var 10..12: x; var bool: y; } in (x, y);
constraint selected = if use_choice then choice() else (12, false) endif;
constraint choice().2 <-> choice().1 mod 2 = 0;
constraint choice().1 mod 2 = parity;
constraint use_choice;
solve satisfy;
