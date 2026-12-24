% A package has several items. Is this its price? The same for items that you choose yourself.
include "sum_pred.mzn";
include "sum_set.mzn";
array[int] of int: item;
array[int] of int: price;
array[int] of set of int: package;
int: low;
int: high;
var min(index_set(package)) - 1..max(index_set(package)) + 1: choice;
var set of array2set(item): chosen;
var low..high: package_price;
var low..high: total;
var bool: right_price;
var bool: right_total;
constraint right_price <-> sum_pred(choice, package, price, package_price);
constraint right_total <-> sum_set(item, price, chosen, total);
solve satisfy;
