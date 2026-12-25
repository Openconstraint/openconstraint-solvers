% An invalid index or zero divisor only falsifies the comparison that needs it.
array[int] of int: price;
var 0..length(price)+1: item;
var 0..2: divisor;
var bool: affordable;
var bool: exact;
var bool: discounted;
constraint affordable <-> price[item] <= 2;
constraint exact <-> price[item] mod divisor = 0;
constraint discounted <-> price[item] div divisor < 2;
solve satisfy;
