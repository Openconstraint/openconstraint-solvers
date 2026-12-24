% First place of the best and the worst jump. Not everybody jumps. Which jumps are good?
include "arg_max.mzn";
include "arg_min.mzn";
int: first;
int: last;
int: low;
int: high;
bool: somebody_jumps;
set of int: Place = first..last;
array[Place] of var opt low..high: jump;
array[Place] of var bool: jumped;
array[Place] of var opt bool: good;
var opt Place: best;
var opt Place: worst;
var opt Place: first_good;
var opt Place: first_other;
var Place: first_jumper;
var Place: first_absent;
constraint forall(p in Place)(jumped[p] = occurs(jump[p]));
constraint forall(p in Place)
    (good[p] = if occurs(jump[p]) then deopt(jump[p]) > 0 else <> endif);
constraint maximum_arg(jumped, first_jumper);
constraint minimum_arg(jumped, first_absent);
constraint if somebody_jumps then
      exists(jumped) /\ best = arg_max(jump) /\ worst = arg_min(jump) /\
      first_good = arg_max(good) /\ first_other = arg_min(good)
    else
      best = arg_max_weak(jump) /\ worst = arg_min_weak(jump) /\
      first_good = arg_max_weak(good) /\ first_other = arg_min_weak(good)
    endif;
solve satisfy;
