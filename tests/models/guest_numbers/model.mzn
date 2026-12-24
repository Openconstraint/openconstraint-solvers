% Guests get table numbers in order of arrival. Number 2 is only used after number 1, and so on.
include "seq_precede_chain.mzn";
int: first;
int: last;
int: low;
int: high;
array[first..last] of var low..high: table_number;
constraint seq_precede_chain(table_number);
solve satisfy;
