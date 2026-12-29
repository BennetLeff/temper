# (c) C1, C6: keyed plugs. No two low-voltage plugs mate: XH2 coil, XH5 heatsink and air bead, XH4 and XH3 as before, PH5, PH4, two 4-pin fan headers
JST = "Connector_JST:JST_"
# J2: 1, 2 heatsink bead; 3 empty; 4, 5 air bead. 5.15 mm to the left, clear of R31 and R32
drop("J2"); rip("HS_SENSE", 36, 25, 38.5, 27.1)
add("J2", JST + "XH_B5B-XH-A_1x05_P2.50mm_Vertical", "B5B-XH-A(LF)(SN)", 31.6, 25.426, 0, "HS_SENSE selv_gnd - AIR_SENSE selv_gnd", "heatsink and air beads", "HS HS_GND EMPTY AIR AIR_GND")
go("HS_SENSE", "3 J2.1 33.174,27 38.4,27")
# J9: the pan's second chip, 2 mm pitch; pin 5 is ground
drop("J9"); rip("rtd2_force_n rtd2_sense_n_ext rtd2_sense_p_ext", 97, 24, 103, 30.2, "2", vias=False)
add("J9", JST + "PH_B5B-PH-K_1x05_P2.00mm_Vertical", "B5B-PH-K-S(LF)(SN)", 105.25, 24.574, 180, "rtd2_force_p rtd2_sense_p_ext rtd2_sense_n_ext rtd2_force_n selv_gnd", "pan's second chip", "FORCE_P SENSE_P SENSE_N FORCE_N GND")
go("rtd2_sense_p_ext", "2 J9.2 103.25,25.8 102.6,26.45 102.6,30.1"); go("rtd2_sense_n_ext", "2 J9.3 101.25,25.8 100.1,26.95 100.1,30.1"); go("rtd2_force_n", "2 J9.4 99.25,25.6 98.1,26.75 97.6,27.25 97.6,30.1")
# J14: the wall cable, now with K2's coil on 3 and 4. 2.7 mm to the left, clear of the hole at (133, 24); D6 goes under it
drop("J14"); rip("bay_node", 114.9, 23, 123.3, 28.4); rip("selv_gnd", 118.8, 24.8, 119.7, 25.8); move("D6", 120.5, 28.7)
add("J14", JST + "PH_B4B-PH-K_1x04_P2.00mm_Vertical", "B4B-PH-K-S(LF)(SN)", 120.5, 23.655, 0, "bay_node selv_gnd K2_12V K2_LOW", "wall current and K2", "WALL_SENSE WALL_GND K2_12V K2_LOW")
go("bay_node", "F 115.0,23.4 119.0,23.4 119.25,23.655 J14.1 120.5,26.85 D6.1 120.5,27.35 122.65,27.35 123.205,27.9 R93.2"); gnd("D6.2 119.7,29.9")
# J15 and J10: the fans' own 4-pin header: 1 ground, 2 +12 V, 3 speed out, 4 speed in
FAN = "Temper_Controller:Molex_47053-1000_1x04_P2.54mm"                                  # peg hole 1.25 by Molex's drawing
drop("J15", "J10", "Q2")
rip("J15_FG", 161, 23, 163, 28.2, "B", vias=False); rip("J15_PWM", 164, 23, 169.5, 30.5); rip("selv_gnd", 164.9, 28, 165.6, 28.7); rip("V12_FAN2", 158.7, 23, 160.1, 29, "B")
add("J15", FAN, "47053-1000", 157.5, 23.426, 0, "selv_gnd V12_FAN2 J15_FG J15_PWM", "fan 2", "GND 12V TACH PWM")
add("J10", FAN, "47053-1000", 193.7, 23.426, 0, "selv_gnd V_BLOWER J10_FG J10_PWM", "fan 1", "GND 12V TACH PWM")
go("V12_FAN2", "B:.6 J15.2 160.04,26.2 158.8,28.9"); go("J15_FG", "B J15.3 162.58,27 161.5,28.1")
rip("V_BLOWER", 186.7, 23, 195, 26, "F"); go("V_BLOWER", "F:.8 186.8,25.9 187.1,25.6 195.3,25.6 196.24,24.66 J10.2")
rip("J10_FG", 199, 23, 199.6, 29, "B", vias=False); go("J10_FG", "B 199.2,28.9 199.2,24.6 198.78,24.18 J10.3")
# U54: fan 2's speed signal to both fans, each through its own open drain, so that a shorted fan lead holds only its own fan
rip("v3v3", 167, 29, 168, 30.5); rip("v3v3", 167.6, 30, 169.1, 31.3, "3", vias=False); rip("FAN2_PWM", 164.9, 31, 167.9, 32, "F", vias=False)
add("U54", "Package_TO_SOT_SMD:SOT-23-6", "SN74LVC2G07DBVR", 168.6, 29.2, 0, "FAN2_PWM selv_gnd FAN2_PWM J10_PWM v3v3 J15_PWM", "speed signal to both fans", "1A GND 2A 2Y VCC 1Y")
add("C149", "Capacitor_SMD:C_0603_1608Metric", "CC0603KRX7R9BB104", 168.72, 26.7, 180, "v3v3 selv_gnd", "U54's supply")
add("D17", "Diode_SMD:D_SOD-523", "ESD5Z5.0T1G", 169.3, 24.6, 180, "J10_PWM selv_gnd", "static at fan 1's speed lead", "K A")
go("v3v3", "3:.3 169,31.2 169.0,33.0 169.26,35.70"); go("v3v3", "F:.3 U54.5 170.0,29.2 o"); gnd("C149.1 169.95,26.1", n="v3v3"); gnd("U54.2 168.3,29.2; D14.2 164.1,28.1; C149.2 167.3,26.2;  D17.2 168.0,24.9")
go("FAN2_PWM", "F U52.5 164.975,31.6 165.6,31.2 167.8,31.2"); go("FAN2_PWM", "F 167.8,31.2 U54.3 166.6,30.15 166.3,29.85 166.3,28.55 166.6,28.25 U54.1")
go("J15_PWM", "B J15.4 165.12,28.88 164.7,29.3 o F D14.1 165.6,28.9 165.6,28.0 166.0,27.6 169.4,27.6 169.74,27.94 U54.6")
rip("selv_gnd", 181.9, 20.9, 182.1, 21.1); rip("selv_gnd", 199.9, 20.9, 200.1, 21.1); via("selv_gnd", 200.2, 21); rip("selv_gnd", 175.5, 21.4, 176.2, 22.4); gnd("D7.2 175.5,20.85")
go("J10_PWM", "F U54.4 170.25,30.15 170.65,29.75 170.65,22.5 170.05,21.9 o B 179.4,21.9 180.4,20.9 183.6,20.9 184.86,22.16 196.0,22.16 196.1,22.26 200.6,22.26 201.32,22.98 J10.4"); go("J10_PWM", "F D17.1 170.65,24.6")
