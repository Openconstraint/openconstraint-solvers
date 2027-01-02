% Is the price of some packs the same as one of these prices? The fee for a fast delivery is so high
% that Choco stores only the bounds of the total.
% Choco 6.0.5 said that two different prices are the same, and then stopped at its own check.
int: pack_price;
int: most_packs;
int: fee;
bool: total_first;
set of int: prices;
var 0..most_packs: packs;
var bool: fast;
var 0..pack_price * most_packs + fee: total;
var prices: price;
var bool: same;
constraint total = pack_price * packs + fee * fast;
% MiniZinc puts the price first if it can choose the order.
constraint if total_first then int_eq_reif(total, price, same) else same <-> price = total endif;
solve :: int_search([packs], input_order, indomain_min) satisfy;
