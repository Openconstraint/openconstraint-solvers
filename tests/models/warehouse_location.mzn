% Opening a warehouse costs 4. Each serves at most three customers. Minimum total cost 18.
set of int: Warehouse = 1..3;
set of int: Customer = 1..5;
array[Customer, Warehouse] of int: shipping =
    [|3, 2, 7
     |4, 1, 3
     |7, 3, 2
     |2, 8, 3
     |7, 9, 2|];
array[Warehouse] of var bool: active;
array[Customer] of var Warehouse: supplier;
constraint forall(c in Customer)(active[supplier[c]]);
constraint forall(w in Warehouse)(count(supplier, w) <= 3);
solve minimize 4 * sum(active) + sum(c in Customer)(shipping[c, supplier[c]]);
