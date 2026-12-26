% A missing divisor acts as one for ordinary division and propagates through weak division.
int: high;
var opt -2..2: amount;
var opt 1..high: divisor;
var opt -2..2: share;
var opt -2..2: strict_share;
var opt -2..2: leftover;
constraint share = amount div divisor;
constraint strict_share = amount ~div divisor;
constraint leftover = amount mod divisor;
solve satisfy;
