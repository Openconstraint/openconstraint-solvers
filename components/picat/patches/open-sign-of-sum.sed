# With sat, the sign of a sum could be wrong in the search for an optimum. For X from 1 to 4 and
# Y #= X + 1, Picat 4.0#4 accepted X = 1 and Y = -2 if the domain of Y still had negative values.
#
# The error is in the predicate sat_gen_cls_add_cvv_aux, whose source is not in Picat's archive.
# picat_bc.h holds its bytecode, all on one line, so this is a sed script and not a patch. For
# C + X #= Y with positive C and X, it compares only the absolute values, and leaves the sign of Y
# open. Usually the domain of Y has lost its negative values by then, but each step of the search
# limits the objective again, and does not repeat that until nothing changes. The code for other
# values of X compares the signs too, so replace
#     X > 0  by  X > 0, Sign of Y = 0
# Two jumps that are never reached make room, so the length of the code does not change. The code
# between them moves. The next line of picat_bc.h marks the operands that are constants.
s/,136,4,0,80552,318,-10,-11,-12,140,6,-12,80501,177,-8,1,177,-11,-1,181,1,171,-13,-14,166,6,-15,26,1861,16,177,-6,1,177,-10,1,181,1,177,-14,2,166,-15,-16,26,1861,17,355,344865,1862,4970,-63,-51,9,5,17,5,120,80549,354,-16,-12,324,6,-17,313,25,-67,-18,130,-18,0,80528,355,1074,1897,25,-23,-31,1,9,5,19,5,120,80548,/,136,4,0,80552,142,-7,0,80552,318,-10,-11,-12,140,6,-12,80503,177,-8,1,177,-11,-1,181,1,171,-13,-14,166,6,-15,26,1861,16,177,-6,1,177,-10,1,181,1,177,-14,2,166,-15,-16,26,1861,17,355,344865,1862,4970,-63,-51,9,5,17,5,354,-16,-12,324,6,-17,313,25,-67,-18,130,-18,0,80528,355,1074,1897,25,-23,-31,1,9,5,19,5,/
/^BYTE bc_optags/{
n
s/[01],/1,/80450
s/[01],/0,/80458
s/[01],/0,/80461
s/[01],/1,/80462
s/[01],/0,/80463
s/[01],/1,/80465
s/[01],/1,/80467
s/[01],/0,/80475
s/[01],/0,/80478
s/[01],/1,/80479
s/[01],/0,/80480
s/[01],/1,/80482
s/[01],/1,/80484
s/[01],/0,/80514
s/[01],/1,/80516
s/[01],/0,/80522
s/[01],/1,/80524
}
