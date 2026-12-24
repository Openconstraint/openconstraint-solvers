# X // Y lost solutions if X cannot be negative and Y can be negative or 0, with cp and with sat.
# For X from 5 to 7 and Y = -3, Picat 4.0#1 found none.
#
# The error is in the predicate lp_canonical_form_idiv_rem, whose source is not in Picat's archive.
# picat_bc.h holds its bytecode, all on one line, so this is a sed script and not a patch. It
# posts X = Q*Y + R with bounds for Q and R. If min(X) >= 0 and min(Y) =< 0, two of them were wrong.
# Neither replacement changes the length of the code, so no address in it moves.

# Q was at least min(X), but it is negative if Y is. It is at least -max(X), so replace
#     add_uiv(MinX, 0, QLow)  by  sub_iuv(0, MaxX, QLow)
s/,319,-4,0,-18,/,326,0,-5,-18,/

# abs(R) $< Y is never true if Y is negative. R is not negative here, so replace
#     abs(R) $< Y  by  R $< abs(Y)
# The branches for a negative X have abs(R) $< abs(Y) already.
s/,200,-20,4522,213,-21,211,5,207,-21,1262,3,/,200,-20,4522,211,3,213,-21,207,-21,1262,5,/
