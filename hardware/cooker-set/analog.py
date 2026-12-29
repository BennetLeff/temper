"""Firmware sensor scaling against the resistors on the locked boards. Run with KiCad's Python.
usage: analog.py controller.kicad_pcb section.kicad_pcb FIRMWARE_DIR [--break]
Resistor and capacitor values come from the part numbers on the board, constants from the C sources."""
import math, re, sys
import pcbnew

ctl, power, fw = sys.argv[1:4]


def board(path):
    parts, nets = {}, {}
    for f in pcbnew.LoadBoard(path).GetFootprints():
        n = {p.GetNumber(): p.GetNetname() for p in f.Pads() if p.GetNumber()}
        parts[f.GetReference()] = (f.GetValue(), n)
    return parts


def ohms(v):
    m = re.match(r"(?:RT|RC)\d{4}[A-Z]{2,3}-?07(\d+)([RKM])(\d*)L$", v)
    if m:
        return float(f"{m[1]}.{m[3] or 0}") * {"R": 1, "K": 1e3, "M": 1e6}[m[2]]
    m = re.match(r"ERA-3AEB(\d{3})(\d)V$", v)
    if m:
        return int(m[1]) * 10.0 ** int(m[2])
    if v == "0603WAF1001T5E":
        return 1e3
    raise ValueError(v)


def farads(v):
    m = re.match(r"GRM1885C1H(\d\d)(\d)JA01D$", v) or re.match(r"CL10B(\d\d)(\d)KB8NNNC$", v) or re.match(r"CC0603KRX7R\dBB(\d\d)(\d)$", v)
    return int(m[1]) * 10.0 ** (int(m[2]) - 12)


def between(b, kind, x, y):
    hit = [r for r, (v, n) in b.items() if re.match(kind + r"\d", r) and set(n.values()) == {x, y}]
    assert len(hit) == 1, (kind, x, y, hit)
    return (ohms if kind == "R" else farads)(b[hit[0]][0])


c, p = board(ctl), board(power)
src = open(f"{fw}/components/control/thermal_mgmt.c").read()
hdr = open(f"{fw}/components/control/thermal_mgmt.h").read()
sig = open(f"{fw}/components/power/include/n21_signal.h").read()
if "--break" in sys.argv:  # the coil input as it was before R8
    src = src.replace(".r_pullup_ohm = 16500.0f", ".r_pullup_ohm = 10000.0f", 1)
macro = {k: float(v) for k, v in re.findall(r"^#define (\w+)\s+([\d.e-]+)f\b", hdr + sig, re.M)}


kv = re.search(r"#define N21_VBUS_K\s+\((.*)\)$", sig, re.M)[1]


def number(text):
    text = re.sub(r"\b([A-Z]\w+)\b", lambda m: repr(macro[m[1]]), text)
    return eval(re.sub(r"(?<=[\d.])f\b", "", text), {"__builtins__": {}})


rows = []
for name, node, filt, buf, adc in (("COIL", "COIL_SENSE", "coil_filt", "coil_buf_out", "COIL_ADC"),
                                   ("SINK", "HS_SENSE", "hs_filt", "hs_buf_out", "HS_ADC"),
                                   ("RIM", "RIM_SENSE", "rim_filt", None, None),
                                   ("BAY", "bay_node", "bay_filt", None, None)):
    body = re.search(r"THERMAL_NTC_%s = \{(.*?)\n\};" % name, src, re.S)[1]
    got = lambda k: number(re.search(r"\.%s = ([^,}]+)" % k, body)[1])
    rows.append((f"{name} pull-up", got("r_pullup_ohm"), between(c, "R", "v3v3", node)))
    rows.append((f"{name} filter R", got("filt_r_ohm"), between(c, "R", node, filt)))
    rows.append((f"{name} filter C", got("filt_c_f"), between(c, "C", filt, "selv_gnd")))
    if adc:
        top, bottom = between(c, "R", buf, adc), between(c, "R", adc, "selv_gnd")
        rows.append((f"{name} divider", got("adc_gain"), bottom / (top + bottom)))
        rows.append((f"{name} node C", got("node_c_f"), between(c, "C", node, "selv_gnd")))
    else:
        assert not [r for r, (_, n) in c.items() if r[0] == "R" and set(n.values()) == {f"{name}_ADC", "selv_gnd"}]
        rows.append((f"{name} divider", got("adc_gain"), 1.0))
top = [ohms(p[r][0]) for r in ("R26", "R27", "R28", "R29")]
low = ohms(p["R30"][0])
u15 = {n: net for r, (v, m) in c.items() if v.startswith("MCP3208") for n, net in m.items()}      # U15's inputs, by the numbers in the pin table
pins = open(f"{fw}/components/hal/include/controller_pins.h").read()
for name, net in (("RMS", "CT_RMS_ADC"), ("REF", "ref2v5"), ("AIR", "AIR_ADC"), ("V15", "V15_ADC"), ("SINK", "HS_ADC2"), ("COIL", "COIL_ADC2"), ("RIM", "RIM_ADC2")):
    rows.append((f"U15 input {name}", int(re.search(rf"#define CTRL_U15_CH_{name}\s+(\d)", pins)[1]), int(next(n for n, k in u15.items() if k == net)) - 1))
rows.append(("15 V divider", float(re.search(r"#define CTRL_V15_DIV\s+([\d.]+)f", pins)[1]), (lambda a, b: a / (a + b))(between(c, "R", "V15_ADC", "selv_gnd"), between(c, "R", "v15_selv", "V15_ADC"))))
rows.append(("bus volts per volt", number(kv), low / (low + sum(top))))
assert p["T1"][0] == "CST3015-200ED"
rows.append(("tank current scale", macro["N21_CT_MON_V_PER_A"], ohms(p["R39"][0]) / 200))
bad = [f"{n}: firmware {a:g}, board {b:g}" for n, a, b in rows if not math.isclose(a, b, rel_tol=2e-3)]
print("\n".join(bad) or f"PASS {len(rows)} sensor scaling values match the boards")
sys.exit(bool(bad))
