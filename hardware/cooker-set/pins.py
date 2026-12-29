"""Firmware pin map against the finished controller board, pad by pad. Run with KiCad's Python.
usage: pins.py controller.kicad_pcb controller_pins.h KICAD_SYMBOL_DIR [--ui ui.kicad_pcb ui_board_map.h] [--break]
Module and expander pad names come from KiCad's own symbol library, nets from the board copper."""
import re, sys
import pcbnew

board, header, symdir = sys.argv[1:4]
# Header name -> board net, where the two were named differently. Everything else must match by name.
ALIAS = {"BOOT_IO0": "I2C_SCL_BOOT", "RTD_FOOD_DRDY_N": "RTD2_DRDY", "RTD_FOOD_CS_N": "RTD2_CS_N",
         "BAY_FAN_ALERT_N": "FAN2_ALERT", "UART_TX": "UART0_TX"}


def names(lib, sym):
    s = open(f"{symdir}/{lib}.kicad_sym").read()
    b = s[s.index(f'(symbol "{sym}"'):]
    b = b[:b.index('\n\t(symbol "', 10)] if '\n\t(symbol "' in b[10:] else b
    return {n: p for p, n in re.findall(r'\(name "([^"]+)".*?\(number "(\d+)"', b, re.S)}


def nets(b, want):
    fps = [f for f in b.GetFootprints() if want in f.GetValue()]
    assert len(fps) == 1, (want, len(fps))
    return {p.GetNumber(): p.GetNetname() for p in fps[0].Pads() if p.GetNumber()}


def gpio(name):
    m = re.fullmatch(r"IO(\d+)", name)
    return int(m[1]) if m else {"USB_D-": 19, "USB_D+": 20, "RXD0": 44, "TXD0": 43}.get(name)


b = pcbnew.LoadBoard(board)
mcu = {gpio(p): nets(b, "ESP32-S3-WROOM-1")[n] for n, p in names("RF_Module", "ESP32-S3-WROOM-1").items() if gpio(p) is not None}
exp = {8 * int(p[1]) + int(p[2]): nets(b, "TCA9555")[n] for n, p in names("Interface_Expansion", "TCA9535PWR").items()
       if re.fullmatch(r"P[01][0-7]", p)}
assert len(mcu) == 36 and len(exp) == 16, (len(mcu), len(exp))
text = open(header).read()
if "--break" in sys.argv:  # swap two PWM pins: the check must fail
    text = text.replace("PWM_HA_MCU        4", "PWM_HA_MCU        5", 1)
bad, seen = [], {"GPIO": set(), "EXP": set()}
for kind, name, num in re.findall(r"^#define CTRL_(GPIO|EXP)_(\w+)\s+(\d+)\b", text, re.M):
    net = (mcu if kind == "GPIO" else exp).get(int(num))
    seen[kind].add(int(num))
    if net is None or net.upper() != ALIAS.get(name, name).upper():
        if not (name.endswith("_RESERVED") and net and re.fullmatch(r"p\d\d", net)):
            bad.append(f"{kind} {name} = {num}: board net is {net!r}")
for kind, table in (("GPIO", mcu), ("EXP", exp)):
    for num, net in table.items():
        if num not in seen[kind] and net and not re.fullmatch(r"p\d\d|io\d+", net, re.I):
            bad.append(f"{kind} {num}: board net {net!r} has no firmware name")
note = ""
if "--ui" in sys.argv:  # the panel's own expander, U1
    ui, head = sys.argv[sys.argv.index("--ui") + 1:][:2]
    exp8 = nets(pcbnew.LoadBoard(ui), "MCP23S08")
    head = open(head).read()
    if "--break" in sys.argv: head = head.replace("UI_BIT_BTN_STOP   (1u << 1)", "UI_BIT_BTN_STOP   (1u << 2)")
    # firmware name -> net; SPARE5 is what the firmware called GP5 before the panel's R2
    NET = {"BTN_START": "GP0_BTN_START", "BTN_STOP": "GP1_BTN_STOP", "BTN_BACK": "GP2_BTN_BACK", "TMAG_CS": "GP3_TMAG_SEL_N", "TMAG_ALERT": "GP4_TMAG_ALERT",
           "FOOD_CS": "GP5_FOOD_SEL_N", "SPARE5": "GP5_FOOD_SEL_N", "BUZZER": "GP6_BUZZER", "TMP_CS": "GP7_TMP_SEL_N"}
    bits = re.findall(r"^#define UI_BIT_(\w+)\s+\(1u << (\d)\)", head, re.M)
    if sorted(int(n) for _, n in bits) != list(range(8)): bad.append(f"panel: the firmware names bits {bits}")
    for name, n in bits:
        net = exp8[str(10 + int(n))]                            # GP0 to GP7 are pads 10 to 17 of the SO-18
        if net != NET.get(name) and not (name == "SPARE5" and net == "GP5_SPARE"): bad.append(f"panel GP{n} {name}: board net is {net!r}")
    if ("SPARE5", "5") in bits and exp8["15"] != "GP5_SPARE": note = "\nNOTE the firmware does not use the panel's food probe yet: panel/FIRMWARE.md"
print("\n".join(bad) or f"PASS {len(seen['GPIO'])} processor and {len(seen['EXP'])} expander pins match the board" + (", and the panel's 8" if "--ui" in sys.argv else "") + note)
sys.exit(bool(bad))
