"""Turn the panel board ui from L1 into R2: food-probe input (U11), a connector in parallel with the three buttons (J11), buttons with better stock.
Run by build.sh with KiCad's Python in a folder that holds panel/board as it was in commit 5aa3a0c2f. On a board that is already R2 it stops and changes nothing.
Every position and every track was chosen by hand; no router is used. Places are in mm as KiCad shows them from the front. "B" parts sit on the back.
"""
import hashlib, re, shutil, sys, uuid
from pathlib import Path
import pcbnew as p

L1 = {"ui.kicad_pcb": "6c56d55e49aab57f9a1e442295cd3f46e9f3c895fcc32295e9ea4c0e7dd9fefa", "ui.kicad_sch": "76ea6f55381aa4c80d4c4c1b63a6a470fd53b1f3073270a6a325b9829e2dbd3b"}
DATE = "2026-12-29"
board, sheet = Path("ui.kicad_pcb").absolute(), Path("ui.kicad_sch").absolute()
if f"R2 {DATE}" in board.read_text() and f'(rev "R2")' in sheet.read_text(): sys.exit(print("already R2: nothing done"))
for f in (board, sheet): assert hashlib.sha256(f.read_bytes()).hexdigest() == L1[f.name], f"{f.name} is not the L1 file"

KICAD = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/"
R603, C603 = ("Resistor_SMD", "R_0603_1608Metric"), ("Capacitor_SMD", "C_0603_1608Metric")
SELECT = "GP5_FOOD_SEL_N"                                       # was GP5_SPARE
FP, SP, SN, FN = "FOOD_FORCE_P", "FOOD_SENSE_P_EXT", "FOOD_SENSE_N_EXT", "FOOD_FORCE_N"
MP, MN, IP, IN = "FOOD_SENSE_P_MID", "FOOD_SENSE_N_MID", "FOOD_SENSE_P", "FOOD_SENSE_N"
BIAS, REF, VA = "FOOD_BIAS", "FOOD_REFIN_N", "FOOD_3V3"
two = lambda a, b: {"1": a, "2": b}
K1, K22, M1, K1P = "0603WAF1001T5E", "0603WAF2201T5E", "RC0603FR-071ML", "RT0603BRD071KL"
N100, N1, COG = "CC0603KRX7R9BB104", "CL10C102JB8NNNC", "GRM31C5C1H104JA01L"
# ref: footprint, x, y, turn, side, value, {pad: net}, {pad: name}
PARTS = {
    "J10": (("Connector_JST", "JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical"), 185.6, 83.75, 270, "B", "B6B-XH-A(LF)(SN)",
            {"1": FP, "2": SP, "3": "GND", "4": "GND", "5": SN, "6": FN}, {}),
    "U13": (("Temper_UI", "USON-10_TI_DQA0010A"), 178.5, 90.0, 180, "B", "TPD4E05U06DQAR",
            {"1": FP, "2": SP, "3": "GND", "4": SN, "5": FN, "6": FN, "7": SN, "8": "GND", "9": SP, "10": FP},
            {"1": "D1+", "2": "D1-", "3": "GND", "4": "D2+", "5": "D2-", "6": "NC_D2-", "7": "NC_D2+", "8": "GND", "9": "NC_D1-", "10": "NC_D1+"}),
    "C40": (C603, 176.3, 84.425, 90, "B", N100, two(FP, "GND"), {}),
    "C41": (C603, 175.3, 88.5, 270, "B", N100, two(SP, "GND"), {}),
    "C42": (C603, 175.3, 91.5, 90, "B", N100, two(SN, "GND"), {}),
    "C43": (C603, 176.3, 95.575, 270, "B", N100, two(FN, "GND"), {}),
    "R47": (R603, 174.4, 85.2, 90, "B", M1, two(SP, BIAS), {}),
    "R48": (R603, 174.4, 94.8, 270, "B", M1, two(SN, BIAS), {}),
    "R49": (R603, 172.1, 86.9, 180, "B", K1P, two(SP, MP), {}),
    "R50": (R603, 172.1, 93.1, 180, "B", K1P, two(SN, MN), {}),
    "C44": (("Capacitor_SMD", "C_1206_3216Metric"), 169.8, 90.0, 270, "B", COG, two(MP, MN), {}),
    "R51": (R603, 168.7, 86.9, 180, "B", K1P, two(MP, IP), {}),
    "R52": (R603, 168.7, 93.1, 180, "B", K1P, two(MN, IN), {}),
    "C45": (("Capacitor_SMD", "C_1206_3216Metric"), 166.5, 90.0, 270, "B", COG, two(IP, IN), {}),
    "C46": (C603, 164.6, 88.45, 270, "B", N1, two(IP, "GND"), {}),
    "C47": (C603, 164.6, 91.55, 90, "B", N1, two(IN, "GND"), {}),
    "U11": (("Package_SO", "SSOP-20_5.3x7.2mm_P0.65mm"), 160.0, 90.0, 270, "B", "MAX31865AAP+T",
            {"1": None, "2": VA, "3": VA, "4": BIAS, "5": BIAS, "6": REF, "7": REF, "8": FP, "9": "GND", "10": IP, "11": IN, "12": FN, "13": "GND",
             "14": "FOOD_SDI", "15": "FOOD_SCLK", "16": "FOOD_CS_CHIP_N", "17": "FOOD_SDO", "18": "GND", "19": "GND", "20": None},
            dict(zip(map(str, range(1, 21)), "DRDY DVDD VDD BIAS REFIN+ REFIN- ISENSOR FORCE+ FORCE2 RTDIN+ RTDIN- FORCE- GND2 SDI SCLK CS SDO DGND GND1 NC".split()))),
    "R41": (("Resistor_SMD", "R_0805_2012Metric"), 160.0, 84.1, 0, "B", "PTFR0805B4K30N9", two(BIAS, REF), {}),
    "C49": (C603, 157.5, 83.7, 90, "B", N100, two(VA, "GND"), {}),
    "C48": (C603, 154.6, 86.2, 180, "B", N100, two(VA, "GND"), {}),
    "C50": (C603, 154.6, 88.0, 180, "B", "CL10A105KB8NNNC", two(VA, "GND"), {}),
    "R40": (("Resistor_SMD", "R_1206_3216Metric"), 153.6, 90.2, 0, "B", "RC1206FR-7W22RL", two("V3V3", VA), {}),
    "R44": (R603, 157.4, 97.0, 270, "B", K22, two("FOOD_SDO", "MISO_LOCAL"), {}),
    "R45": (R603, 158.9, 97.0, 90, "B", K1, two("CS_FOOD_N", "FOOD_CS_CHIP_N"), {}),
    "R42": (R603, 160.4, 97.0, 90, "B", K1, two("J7_SCK", "FOOD_SCLK"), {}),
    "R43": (R603, 161.9, 97.0, 90, "B", K1, two("J7_MOSI", "FOOD_SDI"), {}),
    "U12": (("Package_TO_SOT_SMD", "SOT-23-5"), 144.4, 72.6, 270, "B", "SN74LVC1G32DBVR",
            {"1": SELECT, "2": "BUS_BUSY", "3": "GND", "4": "CS_FOOD_N", "5": "V3V3"}, dict(zip("12345", ("A", "B", "GND", "Y", "VCC")))),
    "C51": (C603, 141.6, 74.6, 270, "B", N100, two("V3V3", "GND"), {}),
    "J12": (("Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal"), 172.0, 95.0, 180, "F", "SJ-3523-SMT-TR", {"S": FN, "T": FP, "R": None}, {"R": "ring", "S": "sleeve", "T": "tip"}),
    "JP1": (("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"), 183.0, 85.0, 270, "F", "open", two(FP, SP), {}),
    "JP2": (("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"), 183.0, 95.0, 270, "F", "open", two(SN, FN), {}),
    "J11": (("Connector_JST", "JST_PH_S6B-PH-SM4-TB_1x06-1MP_P2.00mm_Horizontal"), 71.0, 88.2, 0, "F", "S6B-PH-SM4-TB(LF)(SN)",
            {"1": "BTN_BACK_RAW", "2": "GND", "3": "BTN_START_RAW", "4": "GND", "5": "BTN_STOP_RAW", "6": "GND", "MP": "GND"}, {}),
}
UNFITTED = {"J12"}                                              # the jack's own land, for a case that wants the socket on this board
NEWVALUE = {"SW1": "KSC201GLFS", "SW2": "KSC201GLFS", "SW3": "KSC201GLFS", "R4": K1, "R5": K1, "R6": K1}

# Tracks: net, side, width, points
T = [
    # probe connector, surge array, 100 nF at each line
    (FP, "B", .2, (185.6, 83.75), (184.9, 83.75), (179.65, 89.0), (177.7, 89.0), (177.4, 88.7), (177.4, 85.5), (177.1, 85.2), (162.05, 85.2), (161.625, 85.625), (161.625, 86.5)),
    (SP, "B", .2, (185.6, 86.25), (183.4, 86.25), (180.15, 89.5), (177.0, 89.5), (176.8, 89.3), (176.8, 87.2), (176.5, 86.9), (172.925, 86.9)),
    (SN, "B", .2, (185.6, 93.75), (183.4, 93.75), (180.15, 90.5), (177.0, 90.5), (176.8, 90.7), (176.8, 92.8), (176.5, 93.1), (172.925, 93.1)),
    (FN, "B", .2, (185.6, 96.25), (184.9, 96.25), (179.65, 91.0), (177.7, 91.0), (177.4, 91.3), (177.4, 94.5), (177.1, 94.8), (162.575, 94.8), (162.275, 94.5), (162.275, 93.5)),
    ("GND", "B", .2, (178.0825, 90.0), (181.0, 90.0)), ("GND", "B", .3, (181.0, 90.0), (182.0, 90.0)),
    (SP, "B", .2, (175.3, 87.725), (175.3, 86.9)), (SN, "B", .2, (175.3, 92.275), (175.3, 93.1)),
    ("GND", "B", .3, (175.3, 89.275), (175.3, 90.725)), ("GND", "B", .3, (175.3, 90.0), (173.8, 90.0)),
    ("GND", "B", .3, (176.3, 83.65), (177.5, 83.65)), ("GND", "B", .3, (176.3, 96.35), (177.5, 96.35)),
    # 1 M to bias: an open sense line is pulled away and seen
    (SP, "B", .2, (174.4, 86.025), (174.4, 86.9)), (SN, "B", .2, (174.4, 93.975), (174.4, 93.1)),
    (BIAS, "B", .2, (174.4, 84.375), (174.4, 83.2), (174.1, 82.9), (159.4, 82.9), (159.0875, 83.2125), (159.0875, 84.1)),
    (BIAS, "F", .2, (170.6, 82.9), (170.6, 95.6)), (BIAS, "B", .2, (170.6, 95.6), (174.375, 95.6)),
    # filter
    (MP, "B", .2, (171.275, 86.9), (169.525, 86.9)), (MN, "B", .2, (171.275, 93.1), (169.525, 93.1)),
    (MP, "B", .2, (169.8, 88.5), (169.8, 86.9)), (MN, "B", .2, (169.8, 91.5), (169.8, 93.1)),
    (IP, "B", .2, (167.875, 86.9), (163.1, 86.9)), (IN, "B", .2, (167.875, 93.1), (163.1, 93.1)),
    (IP, "B", .2, (166.5, 88.5), (166.5, 86.9)), (IN, "B", .2, (166.5, 91.5), (166.5, 93.1)),
    (IP, "B", .2, (164.6, 87.675), (164.6, 86.9)), (IN, "B", .2, (164.6, 92.325), (164.6, 93.1)),
    ("GND", "B", .3, (164.6, 89.225), (164.6, 90.775)), ("GND", "B", .3, (164.6, 90.0), (165.7, 90.0)),
    # converter
    (BIAS, "B", .2, (159.025, 86.5), (159.025, 84.3)), (BIAS, "B", .2, (159.675, 86.5), (159.675, 85.3), (159.1, 84.725)),
    (REF, "B", .2, (160.325, 86.5), (160.325, 85.3), (160.9, 84.725)), (REF, "B", .2, (160.975, 86.5), (160.975, 84.3)),
    ("GND", "B", .2, (162.275, 86.5), (162.275, 88.7)), ("GND", "B", .2, (161.625, 93.5), (161.625, 91.5)),
    ("GND", "B", .2, (158.375, 93.5), (158.375, 91.4)), ("GND", "B", .2, (157.725, 93.5), (157.725, 91.9), (158.225, 91.4)),
    (VA, "B", .3, (158.375, 86.5), (158.375, 85.1), (157.75, 84.475)), (VA, "B", .3, (157.725, 86.5), (157.725, 84.7)),
    (VA, "B", .3, (157.5, 84.475), (156.6, 84.475), (155.375, 85.7), (155.375, 90.2)),
    ("GND", "B", .3, (157.5, 82.925), (158.4, 82.925), (158.7, 82.625)),
    ("GND", "B", .3, (153.825, 86.2), (152.7, 86.2)), ("GND", "B", .3, (153.825, 88.0), (152.7, 88.0)), ("V3V3", "B", .3, (152.1375, 90.2), (150.7, 90.2)),
    # serial lines
    ("FOOD_SDO", "B", .2, (159.025, 93.5), (159.025, 94.55), (157.4, 96.175)), ("FOOD_CS_CHIP_N", "B", .2, (159.675, 93.5), (159.675, 95.4), (158.9, 96.175)),
    ("FOOD_SCLK", "B", .2, (160.325, 93.5), (160.325, 96.1)), ("FOOD_SDI", "B", .2, (160.975, 93.5), (160.975, 95.25), (161.9, 96.175)),
    ("J7_SCK", "B", .2, (160.4, 97.825), (160.4, 98.9)), ("J7_SCK", "F", .2, (160.4, 98.9), (160.4, 73.3)),
    ("J7_MOSI", "B", .2, (161.9, 97.825), (161.9, 98.9)), ("J7_MOSI", "F", .2, (161.9, 98.9), (163.4, 97.4), (163.4, 80.0), (164.4, 79.0), (173.8, 79.0), (174.4, 78.4)),
    ("J7_MOSI", "B", .2, (174.4, 78.4), (174.4, 77.2)),
    ("MISO_LOCAL", "B", .2, (157.4, 97.825), (157.4, 98.9)), ("MISO_LOCAL", "F", .2, (157.4, 98.9), (157.4, 84.6), (156.4, 83.6), (135.0, 83.6), (126.3, 74.9)),
    ("MISO_LOCAL", "B", .2, (126.3, 74.9), (126.3, 73.6)),
    ("CS_FOOD_N", "B", .2, (145.35, 73.7375), (145.35, 97.6), (147.35, 99.6), (157.9, 99.6), (158.9, 98.6), (158.9, 97.825)),
    # select gate
    (SELECT, "B", .2, (141.4, 66.2), (141.4, 69.4), (143.45, 71.45)),
    ("BUS_BUSY", "F", .2, (151.2, 65.8), (147.4, 69.6)), ("BUS_BUSY", "B", .2, (147.4, 69.6), (145.1, 69.6), (144.4, 70.3), (144.4, 71.4625)),
    ("GND", "B", .2, (145.35, 71.4625), (145.35, 72.0), (146.5, 73.15), (146.5, 73.8)),
    ("V3V3", "B", .3, (143.45, 73.7375), (141.6, 73.825)), ("V3V3", "B", .3, (143.45, 73.8), (143.45, 75.2)), ("GND", "B", .3, (141.6, 75.375), (141.6, 76.5)),
    # the jack's own land and the two bridges
    (FP, "F", .3, (175.7, 89.1), (177.4, 87.4)), (FN, "F", .3, (175.7, 98.6), (177.0, 98.6), (178.6, 97.0), (178.6, 93.8), (177.4, 92.6)),
    (FP, "F", .2, (185.6, 83.75), (183.6, 83.75), (183.0, 84.35)), (SP, "F", .2, (185.6, 86.25), (183.6, 86.25), (183.0, 85.65)),
    (SN, "F", .2, (185.6, 93.75), (183.6, 93.75), (183.0, 94.35)), (FN, "F", .2, (185.6, 96.25), (183.6, 96.25), (183.0, 95.65)),
    # buttons' connector
    ("BTN_BACK_RAW", "F", .2, (66.0, 85.35), (66.0, 92.2)), ("BTN_BACK_RAW", "B", .2, (66.0, 92.2), (66.0, 95.3)),
    ("BTN_START_RAW", "F", .2, (70.0, 85.35), (70.0, 92.2)), ("BTN_START_RAW", "B", .2, (70.0, 92.2), (72.0, 92.2), (73.2, 93.4), (73.2, 96.7)),
    ("BTN_STOP_RAW", "F", .2, (74.0, 85.35), (74.0, 92.2)), ("BTN_STOP_RAW", "B", .2, (74.0, 92.2), (75.8, 92.2), (79.0, 95.4)), ("BTN_STOP_RAW", "F", .2, (79.0, 95.4), (79.0, 97.7)),
    *[("GND", "F", .3, (x, 85.35), (x, 82.8)) for x in (68.0, 72.0, 76.0)], ("GND", "F", .3, (63.65, 91.1), (62.2, 91.1)), ("GND", "F", .3, (78.35, 91.1), (79.8, 91.1)),
]
VIAS = [("GND", 182.0, 90.0), ("GND", 181.0, 90.0), ("GND", 173.8, 90.0), ("GND", 177.5, 83.65), ("GND", 177.5, 96.35), (BIAS, 170.6, 82.9), (BIAS, 170.6, 95.6), ("GND", 165.7, 90.0),
        ("GND", 162.275, 88.7), ("GND", 161.625, 91.5), ("GND", 158.375, 91.4), ("GND", 158.7, 82.625), ("GND", 152.7, 86.2), ("GND", 152.7, 88.0), ("V3V3", 150.7, 90.2),
        ("J7_SCK", 160.4, 98.9), ("J7_MOSI", 161.9, 98.9), ("J7_MOSI", 174.4, 78.4), ("MISO_LOCAL", 157.4, 98.9), ("MISO_LOCAL", 126.3, 74.9),
        ("BUS_BUSY", 147.4, 69.6), ("GND", 146.5, 73.8), ("V3V3", 143.45, 75.2), ("GND", 141.6, 76.5), (FP, 177.4, 87.4), (FN, 177.4, 92.6),
        ("BTN_BACK_RAW", 66.0, 92.2), ("BTN_START_RAW", 70.0, 92.2), ("BTN_STOP_RAW", 74.0, 92.2), ("BTN_STOP_RAW", 79.0, 95.4), *[("GND", x, 82.8) for x in (68.0, 72.0, 76.0)], ("GND", 62.2, 91.1), ("GND", 79.8, 91.1)]
# Print: text, side, x, y, size
PRINT = [("KEYS: 1 BACK  3 START  5 STOP  2 4 6 GND", "F", 71.0, 80.9, .8), ("PROBE", "B", 185.6, 79.9, 1.0), ("1 F+", "B", 181.3, 82.6, .8), ("6 F-", "B", 181.3, 97.4, .8),
         ("PROBE JACK J12, NOT FITTED", "F", 172.0, 82.4, .8), ("WITH J12: CLOSE JP1 JP2", "F", 172.0, 83.9, .8)]
# Where each new part's name is printed, beside the part: x, y, turn
NAME = {"R42": (160.4, 99.75, 90), "R43": (161.9, 99.75, 90), "R44": (157.4, 99.75, 90), "R45": (158.9, 99.75, 90), "R47": (172.6, 85.2, 0), "R48": (172.6, 94.7, 0), "R49": (170.3, 85.75, 0), "R50": (170.3, 94.25, 0),
        "R51": (168.1, 85.75, 0), "R52": (168.1, 94.25, 0), "C40": (176.3, 82.1, 0), "C43": (176.3, 98.0, 0), "C41": (173.2, 88.45, 0), "C42": (173.4, 91.9, 0), "C44": (168.15, 90.0, 90), "C45": (165.6, 85.75, 0),
        "C46": (165.4, 84.4, 0), "C47": (164.9, 95.9, 0), "U11": (162.9, 84.1, 0), "R41": (160.7, 81.9, 0), "C49": (155.5, 83.35, 0), "C48": (151.0, 86.2, 0), "C50": (151.0, 88.0, 0), "R40": (153.6, 92.1, 0),
        "U12": (147.8, 72.1, 0), "C51": (139.8, 74.6, 0), "U13": (178.9, 87.75, 0), "J10": (181.6, 79.9, 0), "JP1": (180.9, 85.0, 0), "JP2": (180.9, 95.0, 0), "J11": (60.8, 85.0, 0), "J12": (164.8, 88.0, 0)}

# ---------------------------------------------------------------- schematic, plain text
ROOT = re.search(r'\(uuid "([^"]+)"\)', sheet.read_text())[1]
uid = lambda t: str(uuid.uuid5(uuid.UUID(ROOT), "R2 " + t))
FONT, HIDE, SMALL = "(effects (font (size 1.27 1.27)))", "(effects (font (size 1.27 1.27)) hide)", "(effects (font (size 1.016 1.016)))"
fpid = lambda ref: ":".join(PARTS[ref][0])


def pins(ref):
    _, _, _, _, _, _, nets, names = PARTS[ref]
    return [(n, names.get(n, n), nets[n]) for n in nets]


def libsymbol(ref):
    q = pins(ref); rows = (len(q) + 1) // 2; h = 2.54 * rows + 2.54
    o = [f'(pin passive line (at {15.24 if i % 2 else -15.24:.2f} {2.54 * (rows - 1) - 5.08 * (i // 2):.2f} {180 if i % 2 else 0}) (length 2.54) (name "{t}" {SMALL}) (number "{n}" {SMALL}))' for i, (n, t, _) in enumerate(q)]
    props = "\n".join(f'(property "{k}" "{v}" (at 0 {y:.2f} 0) {f})' for k, v, y, f in
                      (("Reference", re.match("[A-Z]+", ref)[0], h + 2.54, FONT), ("Value", PARTS[ref][5], -h - 2.54, FONT), ("Footprint", "", 0, HIDE), ("Datasheet", "", 0, HIDE)))
    return (f'(symbol "Ui:Part_{ref}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)\n{props}\n(symbol "Part_{ref}_0_1" (rectangle (start -12.7 {-h:.2f}) (end 12.7 {h:.2f}) '
            f'(stroke (width 0.254) (type default)) (fill (type background))))\n(symbol "Part_{ref}_1_1"\n' + "\n".join(o) + "\n))")


def instance(ref, x, y):
    q = pins(ref); rows = (len(q) + 1) // 2; h = 2.54 * rows + 2.54; o = []; off = "yes" if ref in UNFITTED else "no"; bom = "no" if ref in UNFITTED or ref.startswith("JP") else "yes"
    for i, (n, _, net) in enumerate(q):
        X, Y = x + (15.24 if i % 2 else -15.24), y - (2.54 * (rows - 1) - 5.08 * (i // 2))
        o.append(f'(global_label "{net}" (shape bidirectional) (at {X:.2f} {Y:.2f} {0 if i % 2 else 180}) (effects (font (size 1.016 1.016)) (justify {"left" if i % 2 else "right"})) (uuid "{uid(ref + n + "label")}"))'
                 if net else f'(no_connect (at {X:.2f} {Y:.2f}) (uuid "{uid(ref + n + "nc")}"))')
    o.append(f'(symbol (lib_id "Ui:Part_{ref}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom {bom}) (on_board yes) (dnp {off}) (uuid "{uid(ref)}")\n'
             f' (property "Reference" "{ref}" (at {x:.2f} {y - h - 1.27:.2f} 0) {FONT})\n (property "Value" "{PARTS[ref][5]}" (at {x:.2f} {y + h + 1.27:.2f} 0) {SMALL})\n'
             f' (property "Footprint" "{fpid(ref)}" (at {x:.2f} {y:.2f} 0) {HIDE})\n (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {HIDE})\n (property "MPN" "{PARTS[ref][5]}" (at {x:.2f} {y:.2f} 0) {HIDE})\n '
             + " ".join(f'(pin "{n}" (uuid "{uid(ref + n)}"))' for n, *_ in q) + f'\n (instances (project "ui" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    return " ".join(o)


s = sheet.read_text()
low = max(float(y) for y in re.findall(r"\(at [-\d.]+ ([-\d.]+)", s))
for ref, v in NEWVALUE.items():
    s, n = re.subn(rf'(\(symbol "Ui:Part_{ref}".*?\(property "Value" ")[^"]+', rf"\g<1>{v}", s, count=1, flags=re.S); assert n == 1, ref
    s, n = re.subn(rf'(\(property "Reference" "{ref}" .*?\(property "Value" ")[^"]+(".*?\(property "MPN" ")[^"]+', rf"\g<1>{v}\g<2>{v}", s, count=1, flags=re.S); assert n == 1, ref
assert s.count('"GP5_SPARE"') >= 2
s = s.replace('"GP5_SPARE"', f'"{SELECT}"').replace('(rev "L1")', '(rev "R2")')
s, n = re.subn(r'\(comment 1 "[^"]*"\)', f'(comment 1 "R2, {DATE}: L1 as changed by panel/edit.py")', s); assert n == 1
i = s.index("(lib_symbols ") + len("(lib_symbols ")
s = s[:i] + " ".join(map(libsymbol, PARTS)) + " " + s[i:]
j = s.rindex("(sheet_instances") if "(sheet_instances" in s else s.rindex(")")
grid = lambda v: round(v / 2.54) * 2.54
s = s[:j] + "\n".join(instance(r, grid(76.2 + 96.52 * (k % 16)), grid(low + 60.96 + 76.2 * (k // 16))) for k, r in enumerate(PARTS)) + "\n" + s[j:]

# ---------------------------------------------------------------- footprint libraries kept with the board
libs = Path("libs")
for lib, name in {v[0] for v in PARTS.values()}:
    d = libs / f"{lib}.pretty"; d.mkdir(exist_ok=True)
    if lib != "Temper_UI" and not (d / f"{name}.kicad_mod").exists(): shutil.copyfile(f"{KICAD}{lib}.pretty/{name}.kicad_mod", d / f"{name}.kicad_mod")
# KiCad's USON-10 with the pads of TI's own land for DQA0010A (data sheet SLVSBO7O): 0.2 wide, ground 0.4 wide, 0.565 long, 0.835 between the rows
t = Path(KICAD + "Package_SON.pretty/USON-10_2.5x1.0mm_P0.5mm.kicad_mod").read_text().replace('(footprint "USON-10_2.5x1.0mm_P0.5mm"', '(footprint "USON-10_TI_DQA0010A"')


def ti(m):
    n = m[1]; x, y = map(float, m[2].split()[:2])
    return m[0].replace(f"(at {m[2]})", f"(at {'-' if x < 0 else ''}0.4175 {y:g} 90)").replace(f"(size {m[3]})", f"(size {0.4 if n in '38' else 0.2} 0.565)")


t, n = re.subn(r'\(pad "(\d+)" smd \w+\s+\(at ([^)]*)\)\s+\(size ([^)]*)\)', ti, t); assert n == 10
(libs / "Temper_UI.pretty/USON-10_TI_DQA0010A.kicad_mod").write_text(t)
for name, model in (("Connector_Audio.pretty/Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", "SJ-3523-SMT"), ("Connector_JST.pretty/JST_PH_S6B-PH-SM4-TB_1x06-1MP_P2.00mm_Horizontal", "S6B-PH-SM4-TB")):
    f = libs / f"{name}.kicad_mod"
    if "Audio" in name:                                          # the print of the jack's barrel would lie beyond the board's edge
        f.write_text(re.sub(r'\t\(fp_line\n\t\t\(start [^)]*\)\n\t\t\(end [^)]*\)\n(?:(?!\n\t\)).)*F\.SilkS.*?\n\t\)\n', lambda m: "" if min(float(v) for v in re.findall(r"\((?:start|end) \S+ (\S+)\)", m[0])) < -6 else m[0], f.read_text(), flags=re.S))
    f.write_text(re.sub(r'\(model "[^"]+"', f'(model "${{KIPRJMOD}}/libs/models3d/{model}-envelope.step"', f.read_text()))
f = libs / "Connector_JST.pretty/JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical.kicad_mod"
if "thermal_gap" not in f.read_text(): f.write_text(f.read_text().replace('(layers "*.Cu" "*.Mask")', '(layers "*.Cu" "*.Mask")\n\t\t(thermal_gap 0.25)'))   # else pins 3 and 4 enclose a scrap of the ground plane
table = Path("fp-lib-table"); u = table.read_text()
for lib in ("Connector_Audio", "Jumper"):
    if f'"{lib}"' not in u: u = u.replace("(version 7)", f'(version 7)\n  (lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/libs/{lib}.pretty") (options "") (descr ""))')
table.write_text(u)

# ---------------------------------------------------------------- board
p.GetSettingsManager().LoadProject(str(board.with_suffix(".kicad_pro")), True)
p.KIID.SeedGenerator(5902)
b = p.LoadBoard(str(board))
V = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y))
LAYER = {"F": p.F_Cu, "B": p.B_Cu}
old = b.FindNet("GP5_SPARE"); old.SetNetname(SELECT); b.BuildListOfNets()


def net(n):
    k = b.FindNet(n)
    if k is None: k = p.NETINFO_ITEM(b, n); b.Add(k)
    return k


for ref, v in NEWVALUE.items():
    f = b.FindFootprintByReference(ref); f.SetValue(v); f.SetField("MPN", v)
for ref, (lib, x, y, turn, side, value, nets, names) in PARTS.items():
    f = p.FootprintLoad(str(libs / f"{lib[0]}.pretty"), lib[1]); f.SetFPID(p.LIB_ID(*lib))
    f.SetReference(ref); f.SetValue(value); f.SetField("MPN", value); f.GetField("MPN").SetVisible(False); f.Value().SetVisible(False)
    b.Add(f); f.SetPosition(V(x, y))
    if side == "B": f.Flip(V(x, y), p.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(turn)
    for q in f.Pads():
        n = q.GetNumber(); q.SetNetCode(0)
        if n: q.SetNet(net(nets[n] or f"unconnected-({ref}-{names.get(n, n)}-Pad{n})"))
    f.SetPath(p.KIID_PATH(f"/{ROOT}/{uid(ref)}"))
    if ref in UNFITTED: f.SetDNP(True); f.SetExcludedFromBOM(True)
    if ref.startswith("JP"): f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
    r = f.Reference(); r.SetTextSize(V(.8, .8)); r.SetTextThickness(p.FromMM(.12))
    x, y, turn = NAME[ref]; r.SetPosition(V(x, y)); r.SetTextAngleDegrees(turn); r.SetKeepUpright(True)
for n, side, w, *pts in T:
    for a, c in zip(pts, pts[1:]):
        t = p.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(p.FromMM(w)); t.SetLayer(LAYER[side]); t.SetNet(b.FindNet(n)); b.Add(t)
for n, x, y in VIAS:
    v = p.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(p.FromMM(.6)); v.SetDrill(p.FromMM(.3)); v.SetNet(b.FindNet(n)); v.SetIsFree(True); b.Add(v)
for d in b.GetDrawings():
    if isinstance(d, p.PCB_TEXT) and d.GetText().startswith("TEMPER UI L1"): d.SetText(f"TEMPER UI R2 {DATE}  front = fascia")
for text, side, x, y, size in PRINT:
    d = p.PCB_TEXT(b); d.SetText(text); d.SetLayer(p.F_SilkS if side == "F" else p.B_SilkS); d.SetPosition(V(x, y)); d.SetTextSize(V(size, size)); d.SetTextThickness(p.FromMM(.15 if size >= 1 else .12)); d.SetMirrored(side == "B"); b.Add(d)
b.BuildConnectivity()
p.ZONE_FILLER(b).Fill(b.Zones())
assert p.SaveBoard(str(board), b)
t = board.read_text(); assert t.count('(copper_finish "HAL lead-free")') == 1
board.write_text(t.replace('(copper_finish "HAL lead-free")', '(copper_finish "ENIG")'))      # flat pads under U13, which has no legs
sheet.write_text(s)
print("R2 written")
