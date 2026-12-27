% Each tank can hold 1.0. The search decides that the contents fit, and then puts a stone of 1.0
% into every tank, so no water is left. Gecode must set the water to 0.0 at once. If a patch leaves
% room for rounding there, the search halves the water in each tank about 1,000 times.
int: tanks;
array[1..tanks] of var 0.0..1.0: water;
array[1..tanks] of var 0..1: stone;
array[1..tanks] of var bool: fits;
constraint forall(i in 1..tanks)(fits[i] <-> 2.0 * water[i] + stone[i] <= 1.0);
solve :: seq_search([
  bool_search(fits, input_order, indomain_max),
  int_search(stone, input_order, indomain_max)
]) satisfy;
