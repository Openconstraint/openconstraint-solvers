% Three couples. Rank 1 is best. No two people would both prefer each other.
set of int: I = 1..3;
array[I, I] of int: men_rank = [|1, 2, 3 |2, 1, 3 |1, 3, 2|];
array[I, I] of int: women_rank = [|3, 1, 2 |1, 2, 3 |2, 3, 1|];
array[I] of var I: wife;
array[I] of var I: husband;
constraint forall(m in I)(husband[wife[m]] = m);
constraint forall(m, w in I)(
    men_rank[m, w] < men_rank[m, wife[m]] ->
    women_rank[w, husband[w]] < women_rank[w, m]
);
solve satisfy;
