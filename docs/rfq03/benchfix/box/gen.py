#!/usr/bin/env python3
"""Single source of the Bench 1 command box. argv: output-directory"""
import csv, json, pathlib, re, sys, uuid

NS = uuid.UUID("6f1c7f0e-0d1b-4c55-9a55-b0c0b0c0b0c0")
uid = lambda s: str(uuid.uuid5(NS, s))
GND, V, P24, FP, FM = "GND", "3V3", "24V", "FIELD+", "FIELD-"
parts = []  # ref, mpn, value, footprint, block, [(pin, name, type, net)]
count = {}
block = ""


# Every net that lives on the 24 V field side of the relay and optocouplers.
FIELD_NETS = "FIELD+ FIELD- FIELD_IN COIL_A+ COIL_B+ SINK_A SINK_B NC_A NC_B K3_ON K3_CHAIN K3_LED BENCH_PLUG BENCH_LED TEST_PLUG TEST_LED OV_K OV_LED OV_REF UV_K UV_LED UV_REF".split()


def ref(prefix):
    count[prefix] = count.get(prefix, 0) + 1
    return f"{prefix}{count[prefix]}"


def add(prefix, mpn, value, fp, pins):
    r = ref(prefix)
    parts.append((r, mpn, value, fp, block, pins))
    return r


R0603, C0603 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"


def res(a, b, value, fp=R0603, mpn=None, tol="1%"):
    size = "1206" if "1206" in fp else "0603"
    code = value.upper()
    if "." in code:  # 4.7k is written 4K7
        code = code[:-1].replace(".", code[-1])
    m = mpn or f"RC{size}FR-07{code}L"
    return add("R", m, value, fp, [("1", "1", "passive", a), ("2", "2", "passive", b)])


CAPS = {"100p": "GRM1885C1H101JA01D", "1n": "GRM1885C1H102JA01D", "4u7": "GRM31CR71H475KA12L", "3n3": "GRM1885C1H332JA01D", "22n": "GRM188R71H223KA01D",
        "100n": "GRM188R71H104KA93D", "330n": "TCC0603X7R334K500CT", "1u": "GRM188R71E105KA12D",
        "10u": "GRM21BR61E106KA73L"}


def cap(a, b, value):
    fp = {"10u": "Capacitor_SMD:C_0805_2012Metric", "4u7": "Capacitor_SMD:C_1206_3216Metric"}.get(value, C0603)
    return add("C", CAPS[value], value, fp, [("1", "1", "passive", a), ("2", "2", "passive", b)])


def diode(a, k, mpn="1N4148W"):
    return add("D", mpn, mpn, "Diode_SMD:D_SOD-123", [("1", "K", "passive", k), ("2", "A", "passive", a)])


def tvs(a, b):
    return add("D", "SMBJ36CA", "SMBJ36CA", "Diode_SMD:D_SMB", [("1", "1", "passive", a), ("2", "2", "passive", b)])


def led(net_a, net_k, color):
    m = {"red": "LTST-C190KRKT", "green": "LTST-C191KGKT", "amber": "LTST-C190KSKT"}[color]
    return add("LED", m, color, "LED_SMD:LED_0603_1608Metric", [("1", "K", "passive", net_k), ("2", "A", "passive", net_a)])


# Logic gates are collected first and packed four or six to a package, in order of use.
gates = {"08": [], "32": [], "00": [], "14": [], "74": [], "cmp": []}


def g2(kind, a, b, y):
    gates[kind].append((a, b, y))
    return y


def tree(kind, nets, out):
    """Two-input tree with named intermediate nets."""
    a = nets[0]
    for i, b in enumerate(nets[1:]):
        a = g2(kind, a, b, out if i == len(nets) - 2 else f"{out}_{i + 1}")
    return a


def inv(a, y):
    gates["14"].append((a, y))
    return y


def ff(d, clk, clr, q, qn):
    gates["74"].append((d, clk, clr, q, qn))


def comp(p, n, y):
    gates["cmp"].append((p, n, y))


def pack():
    std = [("1", "2", "3"), ("4", "5", "6"), ("9", "10", "8"), ("12", "13", "11")]
    ts14 = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"
    for kind, mpn in (("08", "SN74LVC08APWR"), ("32", "SN74LVC32APWR"), ("00", "SN74LVC00APWR")):
        todo = list(gates[kind])
        while todo:
            pins = []
            for i, (a, b, y) in enumerate(std):
                g = todo.pop(0) if todo else (GND, GND, None)
                for pin, net, t in ((a, g[0], "input"), (b, g[1], "input"), (y, g[2], "output")):
                    pins.append((pin, f"{i + 1}{'ABY'[(a, b, y).index(pin)]}", t, net))
            pins += [("7", "GND", "power_in", GND), ("14", "VCC", "power_in", V)]
            add("U", mpn, mpn, ts14, pins); cap(V, GND, "100n")
    todo = list(gates["14"])
    six = [("1", "2"), ("3", "4"), ("5", "6"), ("9", "8"), ("11", "10"), ("13", "12")]
    while todo:
        pins = []
        for i, (a, y) in enumerate(six):
            g = todo.pop(0) if todo else (GND, None)
            pins += [(a, f"{i + 1}A", "input", g[0]), (y, f"{i + 1}Y", "output", g[1])]
        add("U", "SN74LVC14APWR", "SN74LVC14APWR", ts14, pins + [("7", "GND", "power_in", GND), ("14", "VCC", "power_in", V)])
        cap(V, GND, "100n")
    todo = list(gates["74"])
    while todo:
        pins = []
        for n, p in ((1, "2 3 1 5 6 4"), (2, "12 11 13 9 8 10")):
            d, clk, clr, q, qn = todo.pop(0) if todo else (GND, GND, GND, None, None)
            for pin, name, t, net in zip(p.split(), ("D", "CLK", "~{CLR}", "Q", "~{Q}", "~{PRE}"),
                                         ("input", "input", "input", "output", "output", "input"), (d, clk, clr, q, qn, V)):
                pins.append((pin, f"{n}{name}", t, net))
        add("U", "74LVC74APW", "74LVC74APW", ts14, pins + [("7", "GND", "power_in", GND), ("14", "VCC", "power_in", V)])
        cap(V, GND, "100n")
    todo = list(gates["cmp"])
    while todo:
        pins = []
        for n, (o, m, p) in ((1, "123"), (2, "765")):
            g = todo.pop(0) if todo else (GND, VREF, None)
            pins += [(p, f"{n}IN+", "input", g[0]), (m, f"{n}IN-", "input", g[1]), (o, f"{n}OUT", "output", g[2])]
        add("U", "TLV3202AIDGKR", "TLV3202AIDGKR", "Package_SO:VSSOP-8_3x3mm_P0.65mm",
            pins + [("4", "GND", "power_in", GND), ("8", "VCC", "power_in", V)])
        cap(V, GND, "100n")


def conn(name, mpn, fp, nets, prefix="P"):
    return add(prefix, mpn, name, fp, [(str(i + 1), n or f"NC{i + 1}", "passive", n) for i, n in enumerate(nets)])


def timer(drive, node, r, c, out, invert=False):
    """Output changes R*C*0.97 after drive goes high; resets through the diode when it goes low."""
    res(drive, node, r); cap(node, GND, c); diode(node, drive)
    comp(VREF, node, out) if invert else comp(node, VREF, out)


VREF = "VREF"
MF = "temper_box:Molex_Micro-Fit_3.0_43045-{}_Vertical"

block = "Power and reference"
conn("24 V IN", "0430450212", MF.format("0212_2x01_P3.00mm"), ["24V_IN", GND])
add("F", "MF-MSMF030-2", "300 mA PTC", "Fuse:Fuse_1812_4532Metric", [("1", "1", "passive", "24V_IN"), ("2", "2", "passive", "24V_F")])
diode("24V_F", P24, "1N5819HW-7-F"); cap(P24, GND, "4u7"); cap(P24, GND, "4u7")  # 50 V parts on the 24 V rail
add("PS", "R-78E3.3-0.5", "R-78E3.3-0.5", "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT",
    [("1", "+VIN", "power_in", P24), ("2", "GND", "power_in", GND), ("3", "+VOUT", "power_out", V)])
cap(V, GND, "10u"); cap(V, GND, "100n")
add("U", "TLV809EA29DBZR", "TLV809EA29DBZR", "Package_TO_SOT_SMD:SOT-23",
    [("1", "GND", "power_in", GND), ("2", "~{RESET}", "output", "POR_n"), ("3", "VDD", "power_in", V)])
res(V, VREF, "1k")
add("U", "LM4040A20IDBZR", "LM4040A20IDBZR", "Package_TO_SOT_SMD:SOT-23",
    [("1", "K", "passive", VREF), ("2", "A", "passive", GND), ("3", "NC", "passive", GND)])
cap(VREF, GND, "100n")

block = "Connectors to Bench 1"
P4 = ["BIAS_GOOD_C", GND, "BOARD_3V3", GND, "PWM_HA_C", "PWM_LA_C", "PWM_HB_C", "PWM_LB_C", "PERMIT_C", "BUS_FAULT_C",
      "VBUS_P", "VBUS_N", "CT_ZC", "CT_MON", GND, "LINE_ZC"]
conn("to Bench 1 J4", "0430451612", MF.format("1612_2x08_P3.00mm"), P4)
P11 = ["WINDOW_C", GND, "HOLD_A_C", "FIRE_A_C", "HOLD_B_C", "FIRE_B_C", GND, "SENSE_CT", "SENSE_A", "SENSE_B", "SENSE_BUS", GND]
conn("to Bench 1 J11", "0430451212", MF.format("1212_2x06_P3.00mm"), P11)
P12 = [FP, "SINK_A", "NC_A", FP, FM, FP, "SINK_B", "NC_B"]
conn("to Bench 1 J12", "B8B-XH-A(LF)(SN)", "Connector_JST:JST_XH_B8B-XH-A_1x08_P2.50mm_Vertical", P12)
conn("Bench 3.3 V supply", "0430450412", MF.format("0412_2x02_P3.00mm"), ["BOARD_3V3", GND, "BOARD_3V3", GND])
OBS = ["VBUS_P", "VBUS_N", "BIAS_GOOD_C", "BUS_FAULT_C", "SENSE_CT", "SENSE_A", "SENSE_B", "SENSE_BUS"]
for o in OBS:
    res(o, f"OB_{o}", "1k")
conn("Observation", "PZ254V-12-14P", "Connector_PinHeader_2.54mm:PinHeader_2x07_P2.54mm_Vertical",
     [f"OB_{o}" for o in OBS] + ["CT_ZC", "CT_MON", "LINE_ZC", GND, GND, GND])
conn("PWM source", "PZ254V-11-06P", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", ["RAW_HA", "RAW_LA", "RAW_HB", "RAW_LB", GND, V])

block = "24 V field side"
PH = "temper_box:PhoenixContact_MCV_1,5_{0}-G-3.81_1x{0:02d}_P3.81mm_Vertical"
conn("FIELD_24 supply", "1803426", PH.format(2), ["FIELD_IN", FM])
# 1 A fuse; the diode clamps surges and makes a reversed, current-limited supply harmless
add("F", "0466001.NRHF", "1 A", "Fuse:Fuse_1206_3216Metric", [("1", "1", "passive", "FIELD_IN"), ("2", "2", "passive", FP)])
add("D", "SMBJ28A", "SMBJ28A", "Diode_SMD:D_SMB", [("1", "K", "passive", FP), ("2", "A", "passive", FM)])
conn("Bench 1 K1 K2", "1803484", PH.format(8), ["COIL_A+", "SINK_A", "COIL_B+", "SINK_B", "NC_A", FP, FP, "NC_B"])
conn("Mode plug", "1803468", PH.format(6), [FP, "K3_ON", "BENCH_PLUG", "TEST_PLUG", FM, "K3_CHAIN"])
add("K", "SFS3-DC24V", "SFS3-DC24V", "temper_box:Relay_Panasonic_SFS_4pole",
    [("1", "COIL+", "passive", "RLY+"), ("2", "COIL-", "passive", "RLY-"), ("3", "NC1", "passive", P24), ("4", "NC1", "passive", "RLY_NC"),
     ("5", "NO2", "passive", FP), ("6", "NO2", "passive", "COIL_A+"), ("7", "NO3", "passive", FP), ("8", "NO3", "passive", "COIL_B+"),
     ("9", "NO4", "passive", FP), ("10", "NO4", "passive", "K3_CHAIN")])
tvs("RLY+", "RLY-"); tvs("COIL_A+", "SINK_A"); tvs("COIL_B+", "SINK_B"); tvs("K3_CHAIN", FM)
add("Q", "MMBT5551", "MMBT5551", "Package_TO_SOT_SMD:SOT-23",
    [("1", "B", "input", "RLY_G"), ("2", "E", "passive", GND), ("3", "C", "passive", "RLY-")])
res("OK2", "RLY_G", "330R", mpn="RC0603FR-07330RL"); res("RLY_G", GND, "390R", mpn="RC0603FR-07390RL")  # Q1 stays off until OK2 passes about 1.2 V
R1206 = "Resistor_SMD:R_1206_3216Metric"
res(FP, "COIL_A+", "100k", R1206); res(FP, "COIL_B+", "100k", R1206)  # defined coil-pin level with the relay out


def opto(a, k, out):
    add("U", "VO617A-3X017T", "VO617A-3", "Package_DIP:SMDIP-4_W9.53mm",
        [("1", "A", "passive", a), ("2", "K", "passive", k), ("3", "E", "passive", GND), ("4", "C", "passive", out)])
    res(V, out, "10k"); cap(out, GND, "100n")


for src, tag in (("K3_ON", "K3"), ("BENCH_PLUG", "BENCH"), ("TEST_PLUG", "TEST")):
    res(src, f"{tag}_LED", "4.7k", R1206); opto(f"{tag}_LED", FM, f"{tag}_OPT")
for tag, top in (("UV", "76.8k"), ("OV", "95.3k")):
    res(FP, f"{tag}_LED", "3.9k", R1206); res(f"{tag}_LED", f"{tag}_K", "1k")
    add("U", "TL431BIDBZR", "TL431BIDBZR", "Package_TO_SOT_SMD:SOT-23",
        [("1", "K", "passive", f"{tag}_K"), ("2", "REF", "input", f"{tag}_REF"), ("3", "A", "passive", FM)])
    res(FP, f"{tag}_REF", top, **({"mpn": "RT0603BRD0795K3L"} if tag == "OV" else {}))
    res(f"{tag}_REF", FM, "10k", **({"mpn": "RT0603BRD0710KL"} if tag == "OV" else {})); opto(f"{tag}_LED", f"{tag}_K", f"{tag}_OPT")

block = "Panel"
TOG = ["WINDOW", "HOLD_A", "FIRE_A", "HOLD_B", "FIRE_B", "PERMIT", "PWM"]
conn("Panel switches", "PZ254V-12-12P", "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical",
     [V] + [f"SW_{t}" for t in TOG] + ["SW_RESET", "SW_STOP_NC", GND, GND])
conn("E-STOP, 2 NC", "1803455", PH.format(5), ["RLY+", GND, P24, GND, "ESTOP_NC"])
for t in TOG + ["RESET", "STOP_NC"]:
    res(f"SW_{t}", GND, "10k"); res(f"SW_{t}", f"RC_{t}", "10k"); cap(f"RC_{t}", GND, "1u" if t in TOG else "100n")
    inv(f"RC_{t}", {"RESET": "RST_CLK", "STOP_NC": "STOP"}.get(t, f"{t}_n"))
for t in TOG:
    inv(f"{t}_n", f"{t}_T")
inv("STOP", "STOP_n")
for net, node in (("ESTOP_NC", "ESTOP_IN"), ("RLY_NC", "RLY_IN")):
    res(net, node, "8.2k"); res(node, GND, "1.2k"); cap(node, GND, "100n")
inv("ESTOP_IN", "ESTOP_P"); inv("ESTOP_P", "ESTOP_n"); inv("RLY_IN", "RLY_CLOSED"); inv("RLY_CLOSED", "RLY_OFF")

block = "Board feedback"
for sig, node, pull in (("BUS_FAULT_C", "BF_IN", V), ("SENSE_CT", "CT_IN", V), ("SENSE_BUS", "BUS_IN", V),
                        ("SENSE_A", "SA_IN", GND), ("SENSE_B", "SB_IN", GND), ("BIAS_GOOD_C", "BG_IN", GND)):
    res(sig, node, "1k"); res(node, pull, "470k" if sig == "SENSE_BUS" else "100k")  # U72 may be unpowered
    cap(node, GND, "1n" if sig == "SENSE_CT" else "100p")
inv("BF_IN", "BF_n"); inv("CT_IN", "CT_LOW"); inv("CT_LOW", "CT_HI"); inv("BUS_IN", "BUS2_n"); inv("BUS2_n", "BUS2")
inv("SA_IN", "A_OPEN"); inv("A_OPEN", "A_IN"); inv("SB_IN", "B_OPEN"); inv("B_OPEN", "B_IN"); inv("BG_IN", "BG_LOW")
inv("K3_OPT", "K3"); inv("K3", "K3_n"); inv("BENCH_OPT", "BENCH"); inv("TEST_OPT", "TEST")
inv("UV_OPT", "UV_OK"); inv("OV_OPT", "OV_BAD"); inv("OV_BAD", "OV_OK")
res("BOARD_3V3", "V3_UV", "10k", mpn="ERA-3AEB103V"); res("V3_UV", GND, "19.6k", mpn="RT0603BRD0719K6L"); cap("V3_UV", GND, "100p")
res("BOARD_3V3", "V3_OV", "10k", mpn="ERA-3AEB103V"); res("V3_OV", GND, "14.3k", mpn="RT0603BRD0714K3L"); cap("V3_OV", GND, "100p")
comp("V3_UV", VREF, "V3_UV_OK"); comp(VREF, "V3_OV", "V3_OV_OK")
res("VBUS_P", "BUS_P", "10k"); res("VBUS_N", "BUS_N", "10k"); res("BUS_N", V, "115k"); cap("BUS_P", "BUS_N", "100n")
comp("BUS_P", "BUS_N", "BUS1")

block = "Timers"
timer("PWM_Qn", "T_QUIET", "100k", "3n3", "QUIET")          # CT must be silent this long after PWM stops
timer("STOP", "T_STOP", "100k", "22n", "STOPD_n", True)     # normal stop: PWM first, the rest later
timer("FIRED_A", "T_MIRA", "1M", "330n", "A_LATE")
timer("FIRED_B", "T_MIRB", "1M", "330n", "B_LATE")
timer("MAINS_IN", "T_MAINS", "1M", "1u", "MAINS_OK")
timer("PERMIT_Q", "T_ARM", "1M", "100n", "ARMED")
for t in ("PERMIT", "PWM"):  # clock after the clear has gone, so the edge is never lost
    res(f"{t}_T", f"RC_{t}2", "10k"); cap(f"RC_{t}2", GND, "100n"); inv(f"RC_{t}2", f"{t}_D_n"); inv(f"{t}_D_n", f"{t}_CLK")

block = "Trip logic"
tree("08", ["A_IN", "B_IN", "K3", "BUS2", "BUS1"], "MAINS_IN")
g2("00", "A_LATE", "A_OPEN", "MIRA_n"); g2("00", "B_LATE", "B_OPEN", "MIRB_n"); g2("08", "MIRA_n", "MIRB_n", "MIR_n")
tree("08", ["ARMED", "PERMIT_G", "WINDOW_G"], "BIAS_ARM"); g2("00", "BIAS_ARM", "BG_LOW", "BIAS_n")
g2("00", "QUIET", "CT_HI", "CT_n"); g2("08", "V3_UV_OK", "V3_OV_OK", "V3_n"); g2("08", "UV_OK", "OV_OK", "FLD_n")
g2("32", "BENCH", "K3", "BENCH_K3"); g2("32", "BENCH_K3", "BUS2", "NOT_TEST"); g2("00", "TEST", "NOT_TEST", "M1_n")
g2("00", "BENCH", "K3", "M2_n"); g2("32", "BENCH_K3", "TEST", "ANY_MODE"); g2("32", "ANY_MODE", "PERMIT_Qn", "M3_n")
tree("08", ["M1_n", "M2_n", "M3_n"], "MODE_n")
tree("08", ["BF_n", "V3_n", "MIR_n", "BIAS_n", "CT_n", "FLD_n"], "SOFT_n"); g2("32", "SOFT_n", "TEST", "SOFTM_n")
tree("08", ["ESTOP_n", "POR_n", "STOPD_n", "MODE_n"], "HARD_n"); g2("08", "HARD_n", "SOFTM_n", "CLR1_n")
tree("08", [f"{t}_n" for t in TOG] + ["A_OPEN", "B_OPEN", "RLY_OFF", "CT_LOW", "K3_n"], "READY_D")
# Two latches in different packages with their own clear gates. OK needs both; the relay uses OK2 alone.
ff("READY_D", "RST_CLK", "CLR1_n", "OK1", None); g2("08", "OK1", "OK2", "OK")
g2("32", "TEST", "BENCH", "TB"); g2("32", "TB", "MAINS_OK", "PERMIT_D"); g2("08", "OK", "PERMIT_T", "PERMIT_CLR_n")
ff("PERMIT_D", "PERMIT_CLK", "PERMIT_CLR_n", "PERMIT_Q", "PERMIT_Qn")
ff("READY_D", "RST_CLK", "CLR2_n", "OK2", None)
g2("32", "TEST", "ARMED", "PWM_D"); tree("08", ["PERMIT_Q", "WINDOW_T", "HOLD_A_T", "HOLD_B_T"], "RUN_OK"); g2("32", "TEST", "RUN_OK", "PWM_AUTH")
tree("08", ["OK", "PWM_T", "STOP_n", "PWM_AUTH"], "PWM_CLR_n")
ff("PWM_D", "PWM_CLK", "PWM_CLR_n", "PWM_Q", "PWM_Qn")
ff(V, "FIRE_A_G", "HOLD_A_G", "FIRED_A", None); ff(V, "FIRE_B_G", "HOLD_B_G", "FIRED_B", None)

block = "Outputs and lamps"
tree("08", ["PWM_Q", "OK1", "OK2", "STOP_n", "ESTOP_n"], "PWM_EN")
for ph in ("HA", "LA", "HB", "LB"):
    res(f"RAW_{ph}", GND, "10k"); g2("08", f"RAW_{ph}", "PWM_EN", f"PWM_{ph}_G"); res(f"PWM_{ph}_G", f"PWM_{ph}_C", "33R")
g2("08", "PERMIT_Q", "OK", "PERMIT_G")
for t in TOG[:5]:
    g2("08", f"{t}_T", "OK", f"{t}_G")
for t in TOG[:6]:
    res(f"{t}_G", f"{t}_C", "33R")
# Frozen at the trip, but live while RESET is held: shows what still blocks it, and clears the random power-up pattern.
g2("00", "RST_CLK", "RST_CLK", "RST_HELD"); g2("32", "OK", "RST_HELD", "LAMP_LE")
causes = ["ESTOP_n", "BF_n", "V3_n", "MIR_n", "BIAS_n", "CT_n", "FLD_n", "MODE_n"]
add("U", "SN74LVC573APWR", "SN74LVC573APWR", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
    [("1", "~{OE}", "input", GND), ("11", "LE", "input", "LAMP_LE"), ("10", "GND", "power_in", GND), ("20", "VCC", "power_in", V)]
    + [(str(i + 2), f"D{i + 1}", "input", c) for i, c in enumerate(causes)]
    + [(str(19 - i), f"Q{i + 1}", "output", f"L_{c[:-2]}") for i, c in enumerate(causes)])
cap(V, GND, "100n")
for c in causes:
    res(V, f"LA_{c[:-2]}", "470R"); led(f"LA_{c[:-2]}", f"L_{c[:-2]}", "red")
g2("32", "BUS1", "BUS2", "BUS_LIVE")
for net, col in (("OK1", "green"), ("OK2", "green"), ("PERMIT_D", "amber"), ("BUS_LIVE", "red")):
    res(net, f"LG_{net}", "470R"); led(f"LG_{net}", GND, col)
g2("08", "SOFTM_n", "HARD_n", "CLR2_n")
block = "Logic packages"
pack()


# ---------------------------------------------------------------- KiCad output
def safe(s):
    return re.sub(r"[^A-Za-z0-9_.+-]", "_", s)


def symbol(name, prefix, pins, lib=""):
    two = len(pins) == 2 and prefix in ("R", "C", "D", "LED", "F")
    left = [pins[0]] if two else [p for p in pins if p[2] in ("input", "power_in")] or pins[: (len(pins) + 1) // 2]
    if not two and prefix in ("P", "K"):
        left = pins[: (len(pins) + 1) // 2]
    if not two and prefix in ("Q",):
        left = pins[:1]
    if not two and all(p in left for p in pins):
        left = pins[: (len(pins) + 1) // 2]
    right = [p for p in pins if p not in left]
    half = 2.54 if two else 10.16
    rows = max(len(left), len(right))
    top = (rows - 1) * 1.27
    top = round(top / 1.27) * 1.27
    pos = {}
    s = [f'(symbol "{lib}{name}" (pin_numbers (hide {"yes" if two else "no"})) (pin_names (offset 0.5) (hide {"yes" if two else "no"})) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'(property "Reference" "{prefix}" (at 0 {top + 5.08:.2f} 0) (effects (font (size 1.27 1.27))))',
         f'(property "Value" "{name}" (at 0 {top + 3.05:.2f} 0) (effects (font (size 1.27 1.27))))',
         '(property "Footprint" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
         '(property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
         f'(symbol "{name}_1_1" (rectangle (start {-half + (0 if two else 0)} {top + (1.0 if two else 1.9):.2f}) (end {half} {top - (rows - 1) * 2.54 - (1.0 if two else 1.9):.2f}) (stroke (width 0.2) (type default)) (fill (type {"none" if two else "background"})))']
    for side, group in ((-1, left), (1, right)):
        for i, (num, pname, typ, _) in enumerate(group):
            x, y = side * (half + 2.54), top - i * 2.54
            pos[num] = (x, y, side)
            s.append(f'(pin {typ} line (at {x:.2f} {y:.2f} {0 if side < 0 else 180}) (length 2.54) (name "{pname}" (effects (font (size 1.0 1.0)))) (number "{num}" (effects (font (size 1.0 1.0)))))')
    s.append(") (embedded_fonts no))")
    return "\n".join(s), pos, top, rows


def main(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    root = uid("root")
    libs, body, names = {}, [], {}
    columns, y0 = {}, 25.4
    W = {"R": 48, "C": 48, "D": 48, "LED": 48, "F": 48}
    x = 40.64; y = 38.1; last = None; widest = 0
    height = 790
    for r, mpn, value, fp, blk, pins in parts:
        prefix = re.match(r"[A-Z]+", r)[0]
        shape = (prefix, mpn if prefix not in ("R", "C") else prefix, tuple(p[:3] for p in pins))
        if shape not in names:
            base = safe(shape[1] if prefix not in "RC" else prefix)
            if base in names.values():
                base += "_" + str(len(names))
            names[shape] = base
        name = names[shape]
        lib_id = f"box:{name}"
        text, pos, top, rows = symbol(name, prefix, pins)
        libs[name] = text
        need = rows * 2.54 + 12.7 if rows > 1 else 10.16
        if blk != last:
            y += 7.62
        if y + need > height:
            x += 76.2; y = 30.48
        if blk != last:
            body.append(f'(text "{blk}" (exclude_from_sim no) (at {x - 30:.2f} {y:.2f} 0) (effects (font (size 2.5 2.5) (bold yes)) (justify left)) (uuid "{uid(blk)}"))')
            y += 7.62; last = blk
        cy = round((y + top + 5.08) / 2.54) * 2.54
        cx = round(x / 2.54) * 2.54
        y += need
        u = uid(r)
        body.append(f'(symbol (lib_id "{lib_id}") (at {cx:.2f} {cy:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{u}")')
        ty = cy - top - (2.3 if rows == 1 and prefix not in ("P", "PS") else 3.6)
        body.append(f'(property "Reference" "{r}" (at {cx - 3:.2f} {ty:.2f} 0) (effects (font (size 1.1 1.1)) (justify right)))')
        body.append(f'(property "Value" "{value}" (at {cx - 1.5:.2f} {ty:.2f} 0) (effects (font (size 1.1 1.1)) (justify left)))')
        body.append(f'(property "Footprint" "{fp}" (at {cx:.2f} {cy:.2f} 0) (hide yes) (effects (font (size 1.27 1.27))))')
        body.append(f'(property "Datasheet" "" (at {cx:.2f} {cy:.2f} 0) (hide yes) (effects (font (size 1.27 1.27))))')
        body.append(f'(property "MPN" "{mpn}" (at {cx:.2f} {cy:.2f} 0) (hide yes) (effects (font (size 1.27 1.27))))')
        for num, *_ in pins:
            body.append(f'(pin "{num}" (uuid "{uid(r + "." + num)}"))')
        body.append(f'(instances (project "box" (path "/{root}" (reference "{r}") (unit 1)))))')
        for num, _, _, net in pins:
            px, py, side = pos[num]
            ax, ay = cx + px, cy - py
            if net is None:
                body.append(f'(no_connect (at {ax:.2f} {ay:.2f}) (uuid "{uid(r + num + "nc")}"))')
            else:
                body.append(f'(label "{net}" (at {ax:.2f} {ay:.2f} {180 if side < 0 else 0}) (effects (font (size 1.0 1.0)) (justify {"right" if side < 0 else "left"} bottom)) (uuid "{uid(r + num + "l")}"))')
    # power flags for rails fed through connectors or passives
    flag = '(symbol "PWR_FLAG" (power) (pin_numbers (hide yes)) (pin_names (hide yes)) (exclude_from_sim no) (in_bom no) (on_board no) (property "Reference" "#FLG" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27)))) (property "Value" "PWR_FLAG" (at 0 3 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27)))) (property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27)))) (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))) (embedded_fonts no))'
    libs["PWR_FLAG"] = flag
    for i, net in enumerate((GND, P24)):
        fx, fy = 45.72 + i * 25.4, 25.4
        body.append(f'(symbol (lib_id "box:PWR_FLAG") (at {fx} {fy} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "{uid("flg" + net)}") (property "Reference" "#FLG{i + 1}" (at {fx} {fy} 0) (hide yes) (effects (font (size 1.27 1.27)))) (property "Value" "PWR_FLAG" (at {fx} {fy - 2.5} 0) (effects (font (size 1 1)))) (pin "1" (uuid "{uid("flgp" + net)}")) (instances (project "box" (path "/{root}" (reference "#FLG{i + 1}") (unit 1)))))')
        body.append(f'(label "{net}" (at {fx} {fy} 0) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid("flgl" + net)}"))')
    embedded = "\n".join(t.replace(f'(symbol "{n}"', f'(symbol "box:{n}"', 1) for n, t in libs.items())
    sch = (f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{root}") (paper "User" {x + 60:.0f} 840)\n'
           f'(title_block (title "Bench 1 command box and fault latch") (date "2026-12-21") (rev "A HOLD"))\n(lib_symbols\n{embedded}\n)\n'
           + "\n".join(body) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
    (out / "box.kicad_sch").write_text(sch)
    (out / "box.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n' + "\n".join(libs.values()) + "\n)\n")
    (out / "sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "box")(type "KiCad")(uri "${KIPRJMOD}/box.kicad_sym")(options "")(descr "")))\n')
    rules = {"min_clearance": 0.127, "min_track_width": 0.2, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3, "min_via_annular_width": 0.13,
             "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.4, "min_text_height": 1.0, "min_text_thickness": 0.15, "min_silk_clearance": 0.15, "min_resolved_spokes": 1, "solder_mask_to_copper_clearance": 0.0}
    (out / "box.kicad_dru").write_text('(version 1)\n(rule "field side to box side" (constraint clearance (min 1.5mm)) (condition "A.hasNetclass(\'Field\') && !B.hasNetclass(\'Field\') && B.NetName != \'\'"))\n')
    klass = {"name": "Default", "clearance": 0.127, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3, "wire_width": 6, "bus_width": 12}
    (out / "box.kicad_pro").write_text(json.dumps({"meta": {"filename": "box.kicad_pro", "version": 3}, "board": {"design_settings": {"rules": rules}}, "net_settings": {"classes": [klass, {**klass, "name": "Field", "priority": 0}], "netclass_patterns": [{"netclass": "Field", "pattern": "/" + n} for n in FIELD_NETS], "meta": {"version": 4}}, "erc": {"rule_severities": {"footprint_link_issues": "ignore", "lib_symbol_mismatch": "ignore"}}}, indent=1) + "\n")
    # Relay land from Panasonic ASCTB119E p. 2, 4-pole: 10 holes of 1.4 mm, drawn there from below, mirrored here
    xs = (0, 13.97, 19.05, 30.48, 35.56)
    land = {"1": (0, 1), "2": (0, 0), "3": (1, 1), "4": (2, 1), "5": (1, 0), "6": (2, 0), "7": (3, 1), "8": (4, 1), "9": (3, 0), "10": (4, 0)}
    box = lambda layer, m, w: f'(fp_rect (start {-2.05 - m:.2f} {-1.42 - m:.2f}) (end {37.95 + m:.2f} {11.58 + m:.2f}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))'
    (out / "temper_box.pretty").mkdir(exist_ok=True)
    (out / "temper_box.pretty" / "Relay_Panasonic_SFS_4pole.kicad_mod").write_text(
        '(footprint "Relay_Panasonic_SFS_4pole" (version 20241229) (generator "gen.py") (layer "F.Cu")\n'
        '(descr "Panasonic SFS2/SFS3 4-pole force-guided relay, 40 x 13 x 24 mm, component side view, ASCTB119E p. 2")\n(attr through_hole)\n'
        '(property "Reference" "REF**" (at 18 -3 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
        '(property "Value" "Relay_Panasonic_SFS_4pole" (at 18 13.4 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
        + box("F.Fab", 0, 0.1) + "\n" + box("F.SilkS", 0.12, 0.12) + "\n" + box("F.CrtYd", 0.5, 0.05) + "\n"
        + "\n".join(f'(pad "{n}" thru_hole {"rect" if n == "1" else "circle"} (at {xs[c]} {row * 10.16:.2f}) (size 2.6 2.6) (drill 1.4) (layers "*.Cu" "*.Mask"))' for n, (c, row) in land.items())
        + "\n)\n")
    libs_used = sorted({p[3].split(":")[0] for p in parts} - {"temper_box"})
    (out / "fp-lib-table").write_text('(fp_lib_table (version 7) (lib (name "temper_box")(type "KiCad")(uri "${KIPRJMOD}/temper_box.pretty")(options "")(descr ""))'
        + "".join(f'\n(lib (name "{n}")(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{n}.pretty")(options "")(descr ""))' for n in libs_used) + ")\n")
    rows = {}
    for r, mpn, value, fp, *_ in parts:
        rows.setdefault((mpn, value, fp), []).append(r)
    with open(out / "bom.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["MPN", "Value", "Qty", "References", "Footprint"])
        for (mpn, value, fp), refs in sorted(rows.items(), key=lambda kv: kv[1][0]):
            w.writerow([mpn, value, len(refs), " ".join(refs), fp])
    print(len(parts), "parts;", {k: len(v) for k, v in gates.items()})


main(sys.argv[1])
