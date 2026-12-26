% Two rows of lamps. The second row comes later in the order or is equal. Power is limited.
include "lex_lesseq.mzn";
int: lamps;
int: max_power;
int: min_light;
array[1..2, 1..lamps] of int: power;
array[1..2, 1..lamps] of int: light;
array[1..2, 1..lamps] of var bool: on;
constraint lex_lesseq(on[1, ..], on[2, ..]);
constraint sum(row in 1..2, lamp in 1..lamps)(power[row, lamp] * on[row, lamp]) <= max_power;
constraint sum(row in 1..2, lamp in 1..lamps)(light[row, lamp] * on[row, lamp]) >= min_light;
solve satisfy;
