"""Compare independent fixture descriptions, firmware and both controller verifiers."""
import copy
import csv
import importlib.util
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ctrl, fw = map(Path, sys.argv[1:])
pins = [r["net"] for r in csv.DictReader((HERE / "contacts.tsv").open(), delimiter="\t")]
assert pins == ["v3v3", "MCU_EN", "I2C_SCL_BOOT", "UART0_TX", "selv_gnd",
                "USB_DN", "USB_DP", "selv_gnd", "p9", "p10"]


def fixture(order, logger, handoff):
    lead = order.split("## 6.", 1)[1].split("###", 1)[0]
    assert "TC2050-IDC-NL" in lead and "TC2050-IDC-NL" in logger
    assert "D− to pin 6, D+ to pin 7, GND to pin 5 or 8, VBUS not connected" in lead
    assert "pin 3 (IO0) to GND and pin 2 (EN) to GND" in lead
    assert "6 (D−), 7 (D+) and 5 or 8 (ground). Leave USB VBUS disconnected." in logger
    assert "1 3V3, 2 EN, 3 IO0, 4 TXD0, 5 GND, 6 USB D−, 7 USB D+, 8 GND, 9/10 n.c." in handoff


order = (ctrl / "ORDER.md").read_text()
logger = (fw / "tools/home-lab/README.md").read_text()
handoff = (ctrl / "ENCLOSURE-HANDOFF.md").read_text()
fixture(order, logger, handoff)
for file in [ctrl / "elec/src/controller.ato", fw / "test/fixtures/controller-layout/controller.ato"]:
    assert re.findall(r"j_dbg\.p(\d+) ~ (\w+)", file.read_text()) == list(zip(
        map(str, range(1, 9)), "v3v3 mcu_en boot_io0 uart_tx selv_gnd usb_dn usb_dp selv_gnd".split()))
assert "3 IO0, 4 U0TXD" in (ctrl / "DECISIONS.md").read_text()

header = Path("components/hal/include/controller_pins.h")
old = (fw / header).read_text()
new = header.read_text()
assert old.count("J11.3") == 1 and "ROM log only (J11.3)" in old
assert "ROM log only (J11.4). J11.3 is GPIO0 / I2C SCL." in new
assert re.sub(r"/\*.*?\*/", "", old, flags=re.S) == re.sub(r"/\*.*?\*/", "", new, flags=re.S)


def binding(text, config):
    macros = dict(re.findall(r"(?m)^#define (CTRL_\w+)\s+(\w+)", text))
    for key, value in {"BOOT_IO0": 0, "USB_DN": 19, "USB_DP": 20, "UART_TX": 43,
                       "UI_MISO": 44, "UI_DC": 45, "FAN_PWM": 46}.items():
        assert int(macros["CTRL_GPIO_" + key]) == value
    assert macros["CTRL_GPIO_I2C_SCL"] == "CTRL_GPIO_BOOT_IO0"
    assert macros["CTRL_CONSOLE_UART0_ALLOWED"] == "0"
    options = {line for line in config.splitlines() if line.startswith("CONFIG_")}
    assert {'CONFIG_IDF_TARGET="esp32s3"', 'CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions.csv"',
            "CONFIG_PARTITION_TABLE_CUSTOM=y", "CONFIG_ESPTOOLPY_FLASHSIZE_4MB=y",
            "CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y", "CONFIG_ESP_CONSOLE_SECONDARY_NONE=y"} <= options
    assert not any(o.startswith("CONFIG_ESP_CONSOLE_UART") and o.endswith("=y") for o in options)


config = (fw / "sdkconfig.defaults").read_text()
binding(new, config)
hal = (fw / "components/hal/controller_board.c").read_text()
for macro, signal, fn in [("BOOT_IO0", "boot_io0", "I2C"), ("UI_MISO", "ui_miso", "SPI"),
                          ("USB_DN", "usb_dn", "USB"), ("USB_DP", "usb_dp", "USB"),
                          ("UART_TX", "uart_tx", "UART_TX")]:
    assert f'ROW(CTRL_GPIO_{macro}, "{signal}", CTRL_FN_{fn},' in hal
end = 0
for row in csv.reader((fw / "partitions.csv").read_text().splitlines(), skipinitialspace=True):
    if row and not row[0].startswith("#"):
        offset, size = int(row[3], 0), int(row[4], 0)
        assert offset >= end and size > 0
        end = offset + size
assert end == 0x310000 < 4 * 1024**2
print("U586 matched the C41 handoff, controller order, logger, GPIO map and USB console defaults.")


def reject(test, *args):
    try:
        test(*args)
    except AssertionError:
        return
    raise AssertionError("negative test was ineffective")


reject(fixture, order.replace("D− to pin 6", "D− to pin 7"), logger, handoff)
reject(fixture, order, logger.replace("VBUS disconnected", "VBUS connected"), handoff)
reject(fixture, order, logger, handoff.replace("4 TXD0", "3 TXD0"))
reject(binding, new.replace("CTRL_GPIO_UART_TX          43", "CTRL_GPIO_UART_TX          44"), config)
reject(binding, new, config + "\nCONFIG_ESP_CONSOLE_UART_DEFAULT=y\n")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


owner = load("owner", ctrl / "tools/verify_controller.py")
trial = load("trial", Path("tools/verify_controller.py").resolve())
base = owner.attach_resolved(owner.read_netlist(ctrl / "frozen/default.net"),
                             ctrl / "frozen/resolved-components.json")
assert [base.net_of("J11", p) for p in range(1, 11)] == pins


def review(module, netlist):
    report = module.Report()
    module.check_misc(report, netlist)
    return {name: row["ok"] for name, row in report.sections["misc"]["checks"].items()}


checks = review(owner, base)
assert len(checks) == 8 and all(checks.values()) and checks == review(trial, base)
# Mutate netlist copies. Compare the same owner condition and patched condition.
cases = {"swap USB": {6: 7, 7: 6}, "missing D+": {7: None}, "boot/TX": {3: 4, 4: 3},
         "reverse rows": {i: 11-i for i in range(1, 11)}, "spare on reset": {9: 2},
         "missing ground": {8: None}, "missing rail": {1: None}}
for name, edits in cases.items():
    candidate = copy.deepcopy(base)
    for pin, other in edits.items():
        item = ("J11", str(pin))
        candidate.nets[pins[pin-1]].remove(item)
        if other:
            candidate.nets[pins[other-1]].append(item)
    key = "usb_19_20_on_tc2050_debug_land"
    assert review(owner, candidate)[key], name
    assert not review(trial, candidate)[key], name
print("U587 preserved eight owner checks. Rejected seven netlist changes and five fixture or firmware changes.")
