% As guest_numbers, but a guest may not come, and the numbers have another order.
include "value_precede.mzn";
include "value_precede_chain.mzn";
int: guests;
int: low;
int: high;
array[int] of int: order;
bool: whole_order;
array[1..guests] of var opt low..high: table_number;
constraint if whole_order then value_precede_chain(order, table_number)
    else value_precede(order[1], order[2], table_number) endif;
solve satisfy;
