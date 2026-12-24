% Buy whole 1.5 kg bags and top up with loose stock. The scale reads quarter kilograms.
int: quarters;
int: budget;
var 0..3: bags;
var 0.0..2.0: loose;
var bool: express;
var bool: small;
constraint 1.5 * bags + loose = quarters / 4.0;
constraint 2.5 * bags + 2.0 * loose <= budget;
constraint small <-> loose <= 0.5;
constraint express -> loose <= 0.5;
solve satisfy;
