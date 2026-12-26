% A decision set filters the generators. The empty selection has sum zero and product one.
array[int] of int: price;
var set of index_set(price): chosen;
var -6..6: total;
var -6..6: scaled;
var bool: positive;
var bool: free;
constraint total = sum(i in chosen)(price[i]);
constraint scaled = product(i in index_set(price) where i in chosen)(price[i]);
constraint positive <-> forall(i in chosen)(price[i] > 0);
constraint free <-> exists(i in chosen)(price[i] = 0);
solve :: set_search([chosen], input_order, indomain_max, complete) satisfy;
