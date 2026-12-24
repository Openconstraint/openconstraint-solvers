% Tiles with four corners. Keep one of the tiles that turning and flipping make equal. For a tile
% that can only be turned, the turns are listed.
include "var_perm_sym.mzn";
include "var_sqr_sym.mzn";
int: colours;
array[int, 1..4] of int: turns;
array[1..2, 1..2] of var 1..colours: tile;
array[1..4] of var 1..colours: turning_tile;
constraint var_sqr_sym(tile);
constraint var_perm_sym(turning_tile, turns);
solve satisfy;
