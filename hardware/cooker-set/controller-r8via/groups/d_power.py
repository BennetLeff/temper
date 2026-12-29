# (d) C5: the 15 V entrance. J13 -> F1 -> Q5 (two N-FETs, back to back) -> V15_BLW, as before; U53 opens them above 17.9 V and with the plug reversed
rename_zone = [z for n in ("BLW_FEED0", "BLW_FEED1") for z in zone(n)]
for z in rename_zone: b.Remove(z); GONE.append(z)
renet(J13_1="V15_IN")
rip("selv_gnd", 137.4, 22.9, 137.6, 23.1); rip("selv_gnd", 146.4, 22.9, 146.6, 23.1); rip("selv_gnd", 152.9, 22.9, 153.1, 23.1); rip("selv_gnd", 122.9, 32.9, 123.1, 33.1); rip("selv_gnd", 133.2, 43.2, 133.6, 43.5)
# D9 goes down to its load, R15 and R16 beside C9
rip("v15_selv", 133, 29, 136, 32); rip("v15_selv", 134.4, 30, 134.6, 47.4, "B", vias=False); rip("V15_BLW", 138.6, 30, 140.7, 35.5, "F", vias=False); rip("BLW_PG", 131, 23, 138.5, 41.5)
rip("selv_gnd", 131.3, 30.5, 132.4, 31.6)
move("D9", 134.3, 44.4); move("R15", 129.2, 32.75, 180); move("R16", 126.0, 32.75, 180)
go("v15_selv", "B:.8 132.3,44.9 134.5,47.3"); via("v15_selv", 131.75, 44.4); via("v15_selv", 132.85, 44.4); via("v15_selv", 132.3, 45.05); go("v15_selv", "B:.8 131.75,44.4 132.85,44.4 132.3,44.9")
go("V15_BLW", "F:.8 D9.2 137.2,44.7 139.6,45.3")
go("V15_BLW", "F R15.1 131.0,33.2 132.3,34.5 132.3,37.2"); go("BLW_PG", "F R15.2 R16.1 127.6,33.5 o B 136.0,33.5 137.0,34.5 137.0,41.4"); gnd("R16.2 124.7,33.5")
# the parts
R, C = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
add("F1", "Fuse:Fuse_Littelfuse-NANO2-451_453", "0454005.MR", 139.3, 24.3, -90, "V15_IN V15_F", "15 V fuse, 5 A slow")
add("D16", "Diode_SMD:D_SMA", "SMAJ24CA", 127.59, 30.1, 180, "V15_F selv_gnd", "spikes on the 15 V plug", "A1 A2")
add("Q5", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "AO4882", 137.75, 30.75, 0, "V15_S V15_G2 V15_S V15_G1 V15_BLW V15_BLW V15_F V15_F", "reversal and over-voltage switch", "S2 G2 S1 G1 D1 D1 D2 D2")
add("R164", R, "0603WAF100JT5E", 133.3, 30.1, 90, "V15_G2 V15_GATE", "gate, against ringing"); add("R165", R, "0603WAF100JT5E", 131.84, 30.1, 90, "V15_G1 V15_GATE", "gate, against ringing")
add("U53", "Package_TO_SOT_SMD:TSOT-23-8", "LTC4365HTS8#TRPBF", 120.4, 34.6, 0, "V15_F V15_UV V15_OV selv_gnd V15_UV - V15_BLW V15_GATE", "reversal and over-voltage control", "VIN UV OV GND SHDN FAULT VOUT GATE")
add("R160", R, "RC0603FR-07348KL", 117.2, 32.85, -90, "V15_F V15_OV", "over-voltage divider, 17.9 V"); add("R161", R, "RC0603FR-0710KL", 117.2, 35.9, -90, "V15_OV selv_gnd", "over-voltage divider")
add("R162", R, "RC0603FR-07510KL", 120.1, 31.9, 180, "V15_F V15_UV", "keeps UV and SHDN high"); add("R163", R, "RC0603FR-075K1L", 123.7, 33.6, -90, "V15_GATE V15_RC", "soft start"); add("C144", C, "GRM1885C1H103JA01D", 123.7, 36.7, -90, "V15_RC selv_gnd", "soft start")
# heavy copper
pour("V15_IN", "F", "137.5,20.7 145.6,20.7 145.6,25.3 141.3,25.3 141.0,23.6 137.5,23.6", "V15_IN")
pour("V15_F", "F", "137.4,25.3 141.0,25.3 141.35,25.8 141.35,30.55 137.9,30.55 137.9,28.4 137.4,27.9", "V15_F")
pour("V15_BLW", "F", "138.9,31.0 142.3,31.0 142.3,35.4 137.9,35.4 137.9,33.3 138.9,32.9", "V15_BLW")
pour("V15_S", "F", "134.2,28.45 137.6,28.45 137.6,31.75 134.2,31.75 134.2,31.0 136.5,31.0 136.5,29.3 134.2,29.3", "V15_S")
for x, y in ((139.7, 30.1), (140.8, 30.1), (138.5, 30.2), (130.2, 30.65), (129.4, 30.65), (129.4, 29.7)): via("V15_F", x, y)
go("V15_F", "B:.8 139.7,30.1 140.8,30.1"); go("V15_F", "B:1 138.5,30.2 138.05,30.65 129.4,30.65 129.4,29.7")
go("V15_G2", "F Q5.2 134.0,30.35 133.6,30.75 R164.1"); go("V15_G1", "F Q5.4 132.6,32.655 131.84,31.9 R165.1"); go("V15_GATE", "F R164.2 R165.2"); 
go("V15_GATE", "F R164.2 132.57,29.4 o 3 132.17,29.0 126.8,29.0 122.9,32.9 122.6,32.9 o F 122.25,33.25 U53.8"); go("V15_GATE", "F 122.6,32.9 122.8,32.775 R163.1"); go("V15_RC", "F R163.2 C144.1")
go("V15_F", "F D16.1 129.0,31.4 121.4,31.4 R162.1 120.4,32.5 120.4,33.2 119.95,33.625 U53.1"); go("V15_F", "F R162.1 120.925,31.4 120.4,30.9 117.9,30.9 117.2,31.6 R160.1")
go("V15_UV", "F R162.2 118.35,32.8 118.35,34.0 118.6,34.275 U53.2 120.4,34.275 120.4,35.2 120.75,35.575 U53.5"); go("V15_OV", "F R160.2 R161.1"); go("V15_OV", "F 117.2,34.375 117.75,34.925 U53.3")
go("V15_BLW", "F U53.7 122.6,34.275 o 3 123.6,35.275 137.9,35.275 138.423,35.793")
gnd("U53.4 118.45,36.2; R161.2 117.2,37.6; C144.2 124.45,37.3")
for x, y in ((125.3, 29.6), (126.3, 30.7)): via("selv_gnd", x, y)
# (d) C3: K2's driver. EN_24V high closes K2. Its coil hangs on fan 2's 12 V through F2, and returns on its own pin
add("F2", "Fuse:Fuse_1206_3216Metric", "1206L020YR", 153.1, 28.5, 180, "V12_FAN2 K2_12V", "K2's 12 V, resets itself")
add("Q3", "Package_TO_SOT_SMD:SOT-23", "AO3400A", 152.4, 23.6, 180, "EN_24V selv_gnd K2_LOW", "K2's coil", "G S D")
add("R166", R, "RC0603FR-07100KL", 153.2, 26.05, 180, "EN_24V selv_gnd", "holds K2 open")
go("V12_FAN2", "F:.4 J15.2 160.04,24.9 159.34,25.6 156.2,25.6 154.9,26.9 F2.1")
go("EN_24V", "F 156,24.2 155.35,24.2 155.0,24.55 Q3.1"); go("EN_24V", "F 154.875,24.55 R166.1"); gnd("Q3.2 153.34,21.7; R166.2 151.9,26.6")
go("K2_LOW", "F:.3 Q3.3 151.0,24.3 151.0,25.6 o B:.25 151.0,27.45 150.2,28.25 126.95,28.25 126.5,27.8 J14.4"); go("K2_12V", "F:.3 F2.2 150.75,28.75 o B:.25 124.95,28.75 124.5,28.3 J14.3")
