% The price of a parcel grows with its weight, but a voucher leaves only some prices. If all prices
% that the weight allows lie between two of these, MiniZinc 2.11.1 crashed on the last constraint.
set of int: prices;
int: heaviest;
var prices: price;
var 0..heaviest: weight;
constraint price = weight + 1;
constraint price + price >= 0;
solve satisfy;
