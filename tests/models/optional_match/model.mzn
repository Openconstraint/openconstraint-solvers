% As first_match, but every value and the wanted ones can be absent.
include "arg_val.mzn";
int: people;
int: low;
int: high;
bool: must_be_there;
array[1..people] of var opt low..high: number;
array[1..people] of var opt bool: answer;
var opt low..high: wanted;
var opt bool: wanted_answer;
var opt 1..people: place;
var opt 1..people: answer_place;
constraint forall(i in 1..people)
    (answer[i] = if occurs(number[i]) then deopt(number[i]) > 0 else <> endif);
constraint if must_be_there then
      place = arg_val(number, wanted) /\ answer_place = arg_val(answer, wanted_answer)
    else
      place = arg_val_weak(number, wanted) /\ answer_place = arg_val_weak(answer, wanted_answer)
    endif;
solve satisfy;
