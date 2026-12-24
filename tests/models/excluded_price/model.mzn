% The lookup becomes constant after the membership constraint has been posted.
int: fixed;
var 1..2: item;
var 2..3: price = item + 1;
constraint not (price in {1,3});
constraint item = fixed;
solve satisfy;
