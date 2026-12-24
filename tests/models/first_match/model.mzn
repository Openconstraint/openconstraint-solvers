% Find the first place of a number, and the first yes and no. They must be there, or can be absent.
include "arg_val.mzn";
int: first;
int: last;
int: low;
int: high;
bool: must_be_there;
array[first..last] of var low..high: number;
array[first..last] of var bool: answer;
var low..high: wanted;
var opt first..last: place;
var opt first..last: first_yes;
var opt first..last: first_no;
constraint forall(i in first..last)(answer[i] <-> number[i] > 0);
constraint if must_be_there then
      place = arg_val(number, wanted) /\ first_yes = arg_val(answer, true) /\
      first_no = arg_val(answer, false)
    else
      place = arg_val_weak(number, wanted) /\ first_yes = arg_val_weak(answer, true) /\
      first_no = arg_val_weak(answer, false)
    endif;
solve satisfy;
