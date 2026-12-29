# (f) C15 by way of U15: the rim bead read against the supply itself. R173 at the bead's plug keeps U15 and its long lead apart from the trip
add("R173", RR, "RC0603FR-0710KL", 173.3, 22.6, 180, "RIM_SENSE RIM_ADC2", "rim bead to U15")
go("RIM_SENSE", "F D7.1 176.4,22.28 175.6,22.6 R173.1")
go("RIM_ADC2", "F R173.2 171.6,22.6 o 3 171.2,23.0 168.5,23.0 167.76,22.26 156.4,22.26 154.9,23.76 154.9,25.2 152.8,27.3 140,27.3 138.85,28.45 121.6,28.45 o B 121.6,37 120.9,37.7 120.9,85.2 o 3 82.0,85.2 80.3,83.5 75.8,83.5 75.2,84.1 o F U15.7")
# (f) C8: the sounder, on 15 V so that it works without a fan. P03 high sounds it; R174 beats the expander's own pull-up while it is in reset
drop_via = lambda x, y: rip("selv_gnd", x - .1, y - .1, x + .1, y + .1)
drop_via(63, 93); drop_via(73, 93)
renet(U8_7="SOUNDER")
add("J17", JST + "VH_B3P-VH_1x03_P3.96mm_Vertical", "B3P-VH(LF)(SN)", 75.5, 91.7, 180, "SOUND_15V - SOUND_LOW", "sounder", "PLUS EMPTY MINUS")
add("F3", "Fuse:Fuse_1206_3216Metric", "1206L020YR", 61.5, 88.2, 0, "v15_selv SOUND_15V", "sounder's 15 V, resets itself")
add("Q4", "Package_TO_SOT_SMD:SOT-23", "AO3400A", 61.6, 92.3, 0, "SOUNDER selv_gnd SOUND_LOW", "sounder", "G S D"); add("R174", RR, "RC0603FR-0710KL", 57.9, 91.35, 180, "SOUNDER selv_gnd", "keeps the sounder quiet in reset")
go("v15_selv", "F:.5 60.1,86 F3.1"); go("SOUND_15V", "F:.4 F3.2 64.0,89.3 74.7,89.3 75.5,90.1 J17.1"); go("SOUND_LOW", "F:.4 Q4.3 66.0,92.3 J17.3"); gnd("Q4.2 60.66,94.1; R174.2 57.075,90.5")
go("SOUNDER", "F U8.7 172.4,66.325 169.5,66.35 o B 169.5,68 168.3,69.2 168.3,76.8 o 3 92,76.8 o B 92,84.0 87.4,88.6 60.3,88.6 59.5,89.4 59.5,91.35 o F R174.1"); go("SOUNDER", "F 59.5,91.35 Q4.1")
# (f) C9: two 6.35 mm tabs for the earth wires, straight into all four ground pours
TAB = "Temper_Controller:TE_63849-1_Tab_6.35mm"
for r, y, side in (("J18", 83.2, "earth wire to the PE stud"), ("J19", 91.6, "second earth wire to the PE stud")):
    add(r, TAB, "63849-1", 187, y, 0, "selv_gnd", side)
rip("selv_gnd", 182.9, 82.9, 183.1, 83.1); via("selv_gnd", 187, 83.2)                         # 8.4 apart: two insulated push-ons for 14 AWG are 5.7 thick each
for x in (181.2, 187, 191.0):
    for y in (86.2, 88.6, 91.0): via("selv_gnd", x, y)
# (f) C13: three lights
G, RED = "19-217/G7C-AN1P2/6T", "KT-0603R"
for k, (d, r, led, res, src, n) in enumerate((("D18", "R175", G, "RC0603FR-074K7L", "v15_selv", "LED_15V"), ("D19", "R176", G, "0603WAF1001T5E", "v3v3", "LED_3V3"), ("D20", "R177", RED, "0603WAF1001T5E", "LATCHED_FAULT_RB", "LED_TRIP"))):
    x = (128.0, 123.4, 115.5)[k]
    add(r, RR, res, x, 77.6, 180, f"{src} {n}", "lamp's resistor"); add(d, "LED_SMD:LED_0603_1608Metric", led, x, 79.4, 0, f"selv_gnd {n}", "lamp", "K A"); go(n, f"F {r}.2 {x - .825 - .7},77.6 {x - .825 - .7},78.3 {x + .4},78.3 {d}.2"); gnd(f"{d}.1 -0.8,0.6")
go("v15_selv", "F:.25 R175.1 132.7,77.6 o B:.25 132.35,77.25 132.35,70.2 132.75,69.8"); gnd("R176.1 +0.7,0", n="v3v3"); go("LATCHED_FAULT_RB", "F R177.1 117.6,77.6 o B 117.6,71.0 o")
