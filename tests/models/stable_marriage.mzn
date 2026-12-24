% Couples such that no two people would both prefer each other. Rank 1 is best.
int: n;
set of int: I = 1..n;
array[I, I] of int: men_rank;
array[I, I] of int: women_rank;
array[I] of var I: wife;
array[I] of var I: husband;
constraint forall(m in I)(husband[wife[m]] = m);
constraint forall(m, w in I)(
    men_rank[m, w] < men_rank[m, wife[m]] ->
    women_rank[w, husband[w]] < women_rank[w, m]
);
solve satisfy;
