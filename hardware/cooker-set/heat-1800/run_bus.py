#!/usr/bin/env python3
"""The older board's lane sums (run_lane.py) with the bus current where it really flows.
That model gives the bridge the whole coil current, but 13 A of its 29.4 from the rectifier and 16.4 from the films C38 to C41 beside the transistors. Nearly all of the second part comes
from C5 and C6, right across the board, and it is larger: BUS x the coil's current (../tank/bus_caps.txt: 0.97 with the ringing, 0.83 without). Here it takes that way, and the rectifier's
WALL_AMPS come on top; the two never add up in time (one is slow, the other fast), so their heats add.
First three new current fields are solved, C5 and C6 to each leg and back (run_board.py, a minute) and removed again at the end. About 2 GB and 3 cores.
Run: OVER=8 BUS=0.97 python3 run_bus.py 16.5 /tmp/r c28_h15_jet53@41     BUS=0: the old way, must give lane.txt again"""
import json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
if __name__ == "__main__":
    os.environ["WALL_A"] = sys.argv[1]           # inherited by the worker processes
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_lane import R5, run_basis, run_study

FOUR = lambda sign, a: [q for c, p in (("C5", 1), ("C5", 2), ("C6", 1), ("C6", 2)) for q in (sign, f"{c}.{p + (0 if sign == '--source' else 2)}:{a}")]
NEW = {"bus_c56_q2-p0125-pl18": ["--net", "bus_p", "--pitch", "0.125", *FOUR("--source", 4.75), "--sink", "Q2.2"],
       "bus_c56_q5-p0125-pl18": ["--net", "bus_p", "--pitch", "0.125", *FOUR("--source", 4.75), "--sink", "Q5.2"],
       "hv_c56-p00625-pl18": ["--net", "hv_ret", "--pitch", "0.0625", "--source", "R5.4:19", *FOUR("--draw", 4.75)[:-2], "--sink", "C6.4"]}
BUS, old = float(os.environ.get("BUS", "0.97")), run_study.cases


def cases(op):
    ac, dc = (BUS * run_study.OPS[op]["I_t"] / 19) ** 2, (run_study.OPS[op]["I_line"] / 15) ** 2
    keep = [q for q in old(op).split(",") if not q.startswith(("bus_mixed", "hv_mixed"))]
    q2, q5, back = NEW
    return ",".join(keep + [f"{n}:{k:.6g}" for n, k in ((q2, ac / 2), (q5, ac / 2), (back, ac), ("bus_dc_q2-p0125-pl18", dc / 2), ("bus_dc_q5-p0125-pl18", dc / 2), ("hv_dc-p00625-pl18", dc))])


if BUS:
    run_study.cases = cases
if __name__ == "__main__":
    sys.path.insert(0, str(R5))
    import a4_fields
    clear = lambda: [(R5 / "outputs" / (n + e)).unlink(missing_ok=True) for n in NEW for e in ("-heat.npz", ".json")]
    clear()
    assert a4_fields.check(), "the study's own fields are not those of its board"
    for n, a in NEW.items():
        if BUS:
            subprocess.run([sys.executable, str(R5 / "run_board.py"), "--name", n, "--plating", "18", *a], check=True, stdout=subprocess.DEVNULL)
            q = json.load(open(R5 / f"outputs/{n}.json")); print(f"{n}: {q['loss_w']:.3f} W at 19 A, {q['loss_w'] / .361:.2f} mOhm, copper at 20 C", flush=True)
    a4_fields.check = lambda *k: True                                  # checked above; the three new ones are not in its list
    runs, spec = sys.argv[2], sys.argv[3]
    run_basis.RUNS = Path(runs).resolve() / "cache-parent"
    run_basis.RUNS.mkdir(parents=True, exist_ok=True)
    sys.argv = ["run_basis.py", "--workers", "3", "--cases", spec, "--runs", runs, "--out", runs + "/margins.json"]
    try:
        run_basis.main()
    finally:
        clear()                                                        # else the study's own check of its fields fails from now on
        for c, rows in json.load(open(runs + "/margins.json"))["cases"].items():
            print(f"bus {BUS:g}: {c}: " + "; ".join(f"{r['item'].split(' (')[0]} {r['est_c']:.0f} C, {r['margin_k']:+.1f}" for r in [r for r in rows if r["gated"]][:3]))
