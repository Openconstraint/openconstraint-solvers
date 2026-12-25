% Optimisation with MiniZinc search, restart, warm-start and LNS annotations.
% The optimum of x[1] + 2 * x[3] is 4, at x = [0, -1, 2].
string: strategy;
array[1..3] of var -1..2: x;
constraint sum(x) = 1 /\ x[1] != x[2];

ann: primary =
  if strategy = "warm_start" then warm_start(x, [0, 1, 0])
  else int_search(x, first_fail, indomain_max) endif;

ann: secondary =
  if strategy = "restart_luby" then restart_luby(10)
  elseif strategy = "restart_geometric" then restart_geometric(1.5, 10)
  elseif strategy = "restart_none" then restart_none
  elseif strategy = "relax_and_reconstruct" then restart_luby(10)
  else empty_annotation endif;

ann: lns =
  if strategy = "relax_and_reconstruct" then relax_and_reconstruct(x, 50)
  else empty_annotation endif;

solve :: primary :: secondary :: lns maximize x[1] + 2 * x[3];
