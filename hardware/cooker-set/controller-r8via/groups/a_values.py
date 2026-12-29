# (a) values and parts that keep their place
value("R94", "RC0603FR-07100KL"); value("C72", "GRM1885C1H103JA01D")                      # C2: 1 ms filter with a 1 % capacitor in place of a 10 % one
value("C11 C120", "CC0603KRX7R9BB104")                                                    # C12: both 12 V supplies rise in 14.5 ms, not 1.45 ms
value("U3", "TPS3703A4330DSER"); value("U19 U26", "TLV9031QDBVRQ1"); value("U42", "74LVC74APW,118")
value("U21", "MAX823SEUK+T")                                                              # equal to R1's TPS3823A-33DBVR, which JLC has not (README.md). Never TPS3823 without the A: it sticks low if WDI moves during a reset (TI SLVS165O, 7.3.4)
value("R23 R152", "TNPW0603140KBEEA"); value("R47", "TNPW060361K9BEEA")                  # what R1's order list already bought
value("C39 C40", "CL10C102JB8NNNC")
