% Covers MiniZinc's search, restart, warm-start and LNS annotations on one small model.
string: strategy;
array[1..3] of var -1..2: x;
array[1..2] of var bool: b;
array[1..2] of var set of 1..2: s;
constraint sum(x) = 1 /\ x[1] != x[2];
constraint b[1] <-> x[1] > 0;
constraint b[2] <-> x[2] > 0;
constraint s[1] = if x[1] > 0 then {1} else {2} endif;
constraint s[2] = if x[2] > 0 then {1} else {2} endif;

ann: primary =
  if strategy = "input_order" then int_search(x, input_order, indomain_min)
  elseif strategy = "first_fail" then int_search(x, first_fail, indomain_min)
  elseif strategy = "anti_first_fail" then int_search(x, anti_first_fail, indomain_min)
  elseif strategy = "smallest" then int_search(x, smallest, indomain_min)
  elseif strategy = "largest" then int_search(x, largest, indomain_min)
  elseif strategy = "occurrence" then int_search(x, occurrence, indomain_min)
  elseif strategy = "most_constrained" then int_search(x, most_constrained, indomain_min)
  elseif strategy = "max_regret" then int_search(x, max_regret, indomain_min)
  elseif strategy = "dom_w_deg" then int_search(x, dom_w_deg, indomain_min)
  elseif strategy = "impact" then int_search(x, impact, indomain_min)
  elseif strategy = "indomain" then int_search(x, input_order, indomain)
  elseif strategy = "indomain_min" then int_search(x, input_order, indomain_min)
  elseif strategy = "indomain_max" then int_search(x, input_order, indomain_max)
  elseif strategy = "indomain_middle" then int_search(x, input_order, indomain_middle)
  elseif strategy = "indomain_median" then int_search(x, input_order, indomain_median)
  elseif strategy = "indomain_random" then int_search(x, input_order, indomain_random)
  elseif strategy = "indomain_split" then int_search(x, input_order, indomain_split)
  elseif strategy = "indomain_split_random" then int_search(x, input_order, indomain_split_random)
  elseif strategy = "indomain_reverse_split" then int_search(x, input_order, indomain_reverse_split)
  elseif strategy = "indomain_interval" then int_search(x, input_order, indomain_interval)
  elseif strategy = "outdomain_min" then int_search(x, input_order, outdomain_min)
  elseif strategy = "outdomain_max" then int_search(x, input_order, outdomain_max)
  elseif strategy = "outdomain_median" then int_search(x, input_order, outdomain_median)
  elseif strategy = "outdomain_random" then int_search(x, input_order, outdomain_random)
  elseif strategy = "bool_search" then bool_search(b, input_order, indomain_max)
  elseif strategy = "bool_search_random" then bool_search(b, first_fail, indomain_random)
  elseif strategy = "set_search" then set_search(s, input_order, indomain_min)
  elseif strategy = "set_search_outdomain" then set_search(s, first_fail, outdomain_min)
  elseif strategy = "seq_search" then
    seq_search([
      int_search(x, first_fail, indomain_min),
      bool_search(b, input_order, indomain_max),
      set_search(s, input_order, indomain_min),
    ])
  elseif strategy = "nested_search" then
    seq_search([
      seq_search([set_search(s, input_order, indomain_max, complete),
                  bool_search(b, first_fail, indomain_min, complete)]),
      int_search(x[2..3], first_fail, indomain_split, complete)
    ])
  elseif strategy = "empty_search" then seq_search([])
  elseif strategy = "nested_empty_search" then
    seq_search([seq_search([]), int_search(x, input_order, indomain_min)])
  elseif strategy = "nested_warm_start" then
    seq_search([seq_search([warm_start(x, [0, 1, 0])]), int_search(x, input_order, indomain_min)])
  elseif strategy = "empty_array" then int_search([], dom_w_deg, indomain_min)
  elseif strategy = "matrix_search" then
    int_search(array2d(0..0, -1..1, x), input_order, indomain_max)
  elseif strategy = "partial_int" then warm_start(x, [<>, 1, <>])
  elseif strategy = "partial_bool" then warm_start(b, [false, <>])
  elseif strategy = "partial_set" then warm_start(s, [<>, {1}])
  elseif strategy = "conflicting_hint" then warm_start(x, [1, 1, 1])
  elseif strategy = "warm_start" then warm_start(x, [0, 1, 0])
  elseif strategy = "warm_start_array" then
    warm_start_array([warm_start(x, [0, 1, 0]), warm_start(b, [false, true])])
  else int_search(x, first_fail, indomain_min) endif;

ann: secondary =
  if strategy = "restart_luby" then restart_luby(10)
  elseif strategy = "restart_geometric" then restart_geometric(1.5, 10)
  elseif strategy = "restart_linear" then restart_linear(10)
  elseif strategy = "restart_constant" then restart_constant(10)
  elseif strategy = "restart_none" then restart_none
  elseif strategy = "relax_and_reconstruct" then relax_and_reconstruct(x, 50)
  else empty_annotation endif;

solve :: primary :: secondary satisfy;
