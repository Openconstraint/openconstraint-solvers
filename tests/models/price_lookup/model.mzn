% The bounds of the requested price may exclude every entry.
array[int] of int: prices;
int: low;
int: high;
var index_set(prices): item;
var low..high: price;
constraint prices[item] = price;
solve satisfy;
