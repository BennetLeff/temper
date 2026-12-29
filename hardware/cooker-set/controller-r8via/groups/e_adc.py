# (e) C7: eight inputs in place of two. U15 is an MCP3208 (same commands), to the right of its old place; and U14 in the 4 x 4 mm case that is in stock
drop("U15", "U14")
rip("CT_RMS_ADC", 53, 76, 64, 86); rip("EXT_ADC_CS_N", 54, 75.6, 63.6, 80, "F3"); rip("dout", 59, 81, 63, 84); rip("RTD_SCK", 59, 79, 86, 80.5, "F3", vias=False); rip("RTD_SCK", 61.4, 79.5, 61.6, 79.7)
rip("RTD_SDI", 59, 82, 88.1, 83.5, "F3", vias=False); rip("RTD_SDI", 59.6, 82.6, 59.8, 82.8); rip("RTD_SDO", 62, 84, 85, 85, "F", vias=False); rip("ref2v5", 53.3, 79.6, 54.6, 81.7, vias=True)
rip("v3v3", 58.8, 75, 60, 79.6); rip("selv_gnd", 58.8, 75, 60, 78); rip("selv_gnd", 54.4, 82.8, 55, 84.4); rip("selv_gnd", 56, 85, 57.1, 86.2); rip("v3v3", 62, 77.8, 63.4, 79); rip("selv_gnd", 64, 77.8, 65.4, 79)
rip("CT_RMS_CORE", 41, 80, 50, 83); rip("rms_core_in", 41, 75, 45, 78); rip("rms_ibuf", 38, 75, 45, 79.2); rip("rms_in", 40, 79, 46, 85.1, vias=False); rip("rms_in", 45.3, 79.1, 45.7, 79.5)
rip("rms_ignd", 49, 80.6, 51, 82.05); rip("rms_obuf", 47, 77, 57, 87.5); rip("rms_obuf", 52, 74, 57, 78.5); rip("rms_fb", 47, 72, 51, 88); rip("rms_cavg", 49, 75.7, 51.1, 76.6, "F", vias=False)
rip("v15_selv", 49, 77.3, 52, 79, "F", vias=False); rip("selv_gnd", 43.6, 80.6, 46, 81.8); rip("selv_gnd", 49.3, 81.5, 50, 83); rip("selv_gnd", 47, 70, 49, 72); rip("selv_gnd", 51.7, 79.1, 52.6, 80)
RR, CC, X7 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric", "CC0603KRX7R9BB104"
# U14: pins 3 and 4 the input buffer, 9 the rectifier's output to the output buffer at 12
add("U14", "Package_CSP:LFCSP-20-1EP_4x4mm_P0.5mm_EP2.6x2.6mm", "AD8436ACPZ-R7", 47, 79.2, 0, "- rms_core_in rms_ibuf rms_ibuf rms_in - - selv_gnd CT_RMS_CORE selv_gnd rms_ignd CT_RMS_CORE rms_fb rms_obuf v15_selv v15_selv v15_selv - rms_cavg - selv_gnd",
    "coil current, true rms", "DNC1 RMS IBUFOUT IBUFINN IBUFINP IBUFGN DNC7 OGND OUT VEE IGND OBUFINP OBUFINN OBUFOUT OBUFVP IBUFVP VCC CCF CAVG SUM EP")
for x in (46.4, 47.6):
    for y in (78.6, 79.8): via("selv_gnd", x, y)
go("selv_gnd", "F:.25 U14.8 47,80.3"); go("selv_gnd", "F:.25 U14.10 48,80.3")
go("rms_core_in", "F C81.2 43.2,77.5 44.4,78.7 U14.2"); go("rms_ibuf", "F C81.1 38.42,76.02 39.5,77.1 41.4,77.1 43.5,79.2 U14.3 44.9,79.2 44.9,79.7 U14.4")
go("rms_in", "F C80.2 42.3,80.2 U14.5"); go("rms_in", "F 43.4,80.2 43.4,80.9 o B 44.9,82.4 44.9,85.0")
go("CT_RMS_CORE", "F C84.1 47.3,82.6 47.5,82.4 U14.9"); go("CT_RMS_CORE", "F 47.3,82.6 49.7,82.6 50.1,82.2 50.1,80.05 49.75,79.7 U14.12")
go("rms_ignd", "F U14.11 49.2,80.2 49.45,80.45 49.45,81.0 o B 49.45,81.05 50.4,82.0")
move("R104", 51.6, 81.7, 180); move("R105", 51.6, 83.2, 0)
go("rms_fb", "F U14.13 49.8,79.2 50.5,79.9 50.5,81.4 R104.2 R105.1"); go("rms_obuf", "F U14.14 50.4,78.7 50.9,79.2 50.9,80.1 51.3,80.5 52.4,80.5 R104.1"); go("rms_obuf", "F 52.4,80.5 53.0,80.5 53.6,79.9 53.6,77.55 R106.1")
gnd("R105.2 52.4,83.95; C85.2 52.6,79.9")
go("v15_selv", "F:.25 U14.15 50.4,78.2 51.0,77.7 C85.1"); go("v15_selv", "F:.25 U14.16 48,76.75 48.2,76.6 50.9,76.6 C85.1"); go("v15_selv", "F:.25 U14.17 47.5,76.75 47.65,76.6 48.2,76.6")
go("rms_cavg", "F U14.19 46.5,76.3 47.0,75.8 50.9,75.8")
# U15 and what stands before it: every input has its own resistor, so a fault in this chip cannot take a protection's sensor with it
add("U15", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "MCP3208T-CI/SL", 74.5, 80.9, 0, "CT_RMS_ADC ref2v5 AIR_ADC V15_ADC HS_ADC2 COIL_ADC2 RIM_ADC2 selv_gnd selv_gnd EXT_ADC_CS_N RTD_SDI dout RTD_SCK selv_gnd v3v3 v3v3",
    "coil rms, 2.5 V, beads, 15 V", "CH0 CH1 CH2 CH3 CH4 CH5 CH6 CH7 DGND CS DIN DOUT CLK AGND VREF VDD")
move("C88", 80.4, 76.9, 0); move("R107", 81.3, 81.5, 0); move("D8", 58.3, 79.4, 90); move("C87", 68.7, 77.0, 180)
for k, (r, c, a, z, what) in enumerate((("R168", "C146", "AIR_SENSE", "AIR_ADC", "air bead"), ("R170", "C150", "V15_ADC", "selv_gnd", "15 V"), ("R171", "C147", "hs_buf_out", "HS_ADC2", "heatsink bead"), ("R172", "C148", "coil_buf_out", "COIL_ADC2", "coil bead"))):
    y = 78.48 + 1.48 * k
    add(r, RR, "0603WAF1001T5E" if r != "R170" else "RC0603FR-0712K1L", 64.9, y, 0, f"{a} {z}", what + " to U15"); add(c, CC, X7, 68.7, y, 180, f"{z if r != 'R170' else a} selv_gnd", what + " at U15")
add("C151", CC, X7, 68.7, 84.4, 180, "RIM_ADC2 selv_gnd", "rim bead at U15")
add("R167", RR, "RT0603BRD0710KL", 61.7, 78.48, 0, "v3v3 AIR_SENSE", "air bead pull-up"); add("R169", RR, "RC0603FR-07100KL", 61.7, 79.96, 0, "v15_selv V15_ADC", "15 V to U15")
for c in ("C87", "C146", "C150", "C147", "C148", "C151"): gnd(c + ".2 -0.75,0")
gnd("R170.2 +0.6,0"); gnd("R167.1 60.15,79.0", n="v3v3")
go("AIR_ADC", "F R168.2 66.2,78.05 66.5,77.74 68.7,77.74 C146.1 U15.3"); go("V15_ADC", "F R169.2 R170.1 64.1,79.6 64.48,79.22 68.7,79.22 C150.1 U15.4"); go("HS_ADC2", "F R171.2 66.2,80.95 66.45,80.70 68.7,80.70 C147.1 U15.5")
go("COIL_ADC2", "F R172.2 66.2,82.43 66.45,82.18 68.7,82.18 C148.1 U15.6"); go("RIM_ADC2", "F C151.1 U15.7")
go("CT_RMS_ADC", "F R106.2 56.9,77.0 57.0,77.1 65.9,77.1 66.7,76.3 69.1,76.3 C87.1"); go("CT_RMS_ADC", "F 69.1,76.3 70.0,76.3 U15.1"); go("CT_RMS_ADC", "F D8.3 58.3,77.1"); gnd("D8.1 +0,0.8"); gnd("D8.2 +0,0.8", n="v3v3")
go("ref2v5", "2 53.4,79.7 54.6,80.9 o 3 57.76,77.74 70.6,77.74 70.9,77.725 o F U15.2")
gnd("U15.8 70.3,85.6; U15.9 78.6,85.345; U15.14 78.6,78.995; C88.2 82.0,76.9"); gnd("C88.1 79.6,77.8", n="v3v3"); go("v3v3", "F:.3 U15.16 77.9,76.455 78.35,76.9 C88.1"); go("v3v3", "F:.3 U15.15 78.1,77.725 78.35,77.5 78.35,76.9")
go("RTD_SCK", "F U15.13 79.0,80.265 o 3 79.665,79.6 85.7,79.6"); go("RTD_SDI", "F U15.11 79.2,82.8 o 3 87.9,82.8 88.0,82.7"); go("dout", "F U15.12 R107.1"); go("RTD_SDO", "F R107.2 82.7,81.5 84.6,83.4 84.6,84.5")
rip("EXT_ADC_CS_N", 63.4, 75.6, 201.3, 76, "F", vias=False); go("EXT_ADC_CS_N", "F R108.2 83.3,75.87 o 201.2,75.7"); go("EXT_ADC_CS_N", "B 83.3,75.87 82.6,76.57 82.6,83.4 81.8,84.2 79.3,84.2 o F U15.10")
go("v15_selv", "F:.25 58.8,85.7 59.3,85.2 59.3,82.2 60.9,80.6 R169.1")
# the long ways: air bead along the top edge and down; the two buffered beads down from their buffers
go("AIR_SENSE", "B J2.4 39.1,22 40.1,21 64.3,21 65.3,22 65.3,64 63.3,66 63.3,78.48 o F R168.1"); go("AIR_SENSE", "F R167.2 63.3,78.48")
go("hs_buf_out", "F 67.3,55.0 67.3,54.35 o B 67.3,73 64.7,75.6 64.7,80.9 64.16,81.44 63.3,81.44 o F R171.1")
go("coil_buf_out", "B 69.9,33.6 69.2,34.3 69.2,81.5 68.52,82.18 64.04,82.18 63.3,82.92 o F R172.1")
