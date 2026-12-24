# In a condition, 2 * X was taken for 3 * X, with sat. For B #<=> (Y #= 2 * X) and B = 1,
# Picat 4.0#1 accepted X = 1 and Y = 3, and rejected X = 1 and Y = 2.
#
# The error is in the predicate sat_gen_cls_scm, whose source is not in Picat's archive.
# picat_bc.h holds its bytecode, all on one line, so this is a sed script and not a patch. If C - 1
# is a power of 2, the predicate posts C * X as X + (X << K). K must be log2(C - 1), but it was
# log2(C), rounded down. That is the same for 3, 5, 9 and so on, and wrong only for 2. The code has
# C - 1 in a variable already, so replace
#     log2(C)  by  log2(C - 1)
# This does not change the length of the code, so no address in it moves.
s/,209,70397,2,21,-32,351,/,209,70397,2,-19,-32,351,/
