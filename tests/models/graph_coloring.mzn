% A cycle of odd length needs three colours, even though no three vertices form a clique.
array[1..5] of var 1..5: colour;
constraint forall(i in 1..5)(colour[i] != colour[i mod 5 + 1]);
solve minimize max(colour);
