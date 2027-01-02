% Where can the second guest sit? The seat of the first one is not printed, but the search decides it
% first, so it finds two of the seats twice.
% Choco 6.0.5 counted these twice for a limit on the number of solutions.
var 1..2: first :: no_output;
var 0..3: second;
constraint first != second;
solve :: int_search([first, second], input_order, indomain_min) satisfy;
