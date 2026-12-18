"""Replay the saved U21 observations. No network, target or GPIO use."""
import csv
from pathlib import Path
import sys

BASE = "TPS3823A-33DBVR"
ALT = BASE + "G4"
FW = Path("../../../firmware")


def rows(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.reader(f, delimiter="\t"))


def inventory(balance, jlc, mouser):
    assert balance[:8] == ["C702191", "r8 U21", BASE, "3", "1", "0", "-3", "short"]
    assert [[r[1], r[2], r[4], r[5]] for r in jlc] == [
        ["C702191", BASE, "SOT-23-5", "0"], ["C43695307", ALT, "-", "0"]]
    assert all(r[3] == "Texas Instruments" and r[6:8] == ["JLCPCB", "live_lookup"] for r in jlc)
    assert [r[1:6] for r in mouser] == [
        ["595-TPS3823A-33DBVR", "Texas Instruments", BASE, "MouseReel", "0"],
        ["595-PS3823A-33DBVRG4", "Texas Instruments", ALT, "Cut Tape", "1140"]]


def sequencing(main, state):
    task = main.split("static void control_task(void *arg) {")[1].split("\n}")[0]
    update = state.split("void state_machine_update(void) {")[1].split("\n}")[0]
    assert task.index("ctrl_board_poll_expander();") < task.index("state_machine_update();")
    assert "watchdog_hardware_feed();" in update


def rejects(fn, *args):
    try:
        fn(*args)
    except (AssertionError, ValueError):
        return
    raise RuntimeError("altered evidence accepted")


if not __debug__:
    raise RuntimeError("assertions required")

balance, = [r for r in rows("../lotcheck/balances.tsv") if r[0] == "C702191"]
jlc = [r for r in rows("../lotcheck/live.tsv") if r[0] == BASE]
mouser = [r for r in rows("../lotcheck/distributors.tsv") if r[0] == "mouser"]
inventory(balance, jlc, mouser)
for index, wrong in [(2, ALT), (2, "TPS3823-33DBVR"), (3, "0")]:
    changed = balance.copy()
    changed[index] = wrong
    rejects(inventory, changed, jlc, mouser)
for index, wrong in [(1, "C702191"), (4, "SOT-23-5"), (5, "3")]:
    changed = [r.copy() for r in jlc]
    changed[1][index] = wrong
    rejects(inventory, balance, changed, mouser)
print("U641 verified base shortage 3. G4 remains separate. Six controls rejected.")

owner, = [r for r in rows("../railwindow/results.tsv") if r[0] == "owner"]
floor_mv = 3000 + 200  # TI SLVS165O §§6.6–6.8
assert round(float(owner[4]) * 1000 - floor_mv, 3) == 38.540
assert 3135 - floor_mv == -65
print("U642 verified 3200 mV timing supply screen, owner model +38.540 mV, contract floor -65 mV.")

main = (FW / "main/main.c").read_text()
state = (FW / "main/state_machine.c").read_text()
sequencing(main, state)
for call in ["ctrl_board_poll_expander();", "state_machine_update();"]:
    rejects(sequencing, main.replace(call, ""), state)
rejects(sequencing, main, state.replace("watchdog_hardware_feed();", ""))
probe = rows(sys.argv[1])
assert probe[3] == ["50001", "1", "1", "0", "0"]
falls = [int(i) for i, level in probe[9:] if level == "0"]
assert falls == [2, 4, 6]
for interval, reserve in [(10, 880), (400, 100), (450, 0)]:
    assert min(900 - interval * (b - a) for a, b in zip(falls, falls[1:])) == reserve
print("U643 replayed seven cache cases and six writes. Stale high reads false at age 50001 us. Three controls rejected.")
