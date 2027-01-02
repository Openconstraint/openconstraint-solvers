% Is the price of some packs the same as one of these prices? The pack costs so much that Choco
% stores only the bounds of the total.
% Choco 6.0.5 said that two different prices are the same, and then stopped at its own check.
int: pack_price;
int: most_packs;
set of int: prices;
var 0..most_packs: packs;
var 0..pack_price * most_packs: total;
var prices: price;
var bool: same;
constraint total = pack_price * packs;
constraint same <-> price = total;
solve :: int_search([packs], input_order, indomain_min) satisfy;
