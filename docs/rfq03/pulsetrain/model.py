"""Produce and sample an offline ngspice comparison using the U619 line model."""
from pathlib import Path
import math
import subprocess
import sys

# All times in microseconds relative to a missing final HIGH sample.
cases = {
    "missing": [],
    "true": [],
    **{f"single{d}": [(0, d)] for d in (2, 22, 40, 72, 82, 100, 120, 132)},
    "earlier132": [(-10, 132)],
    "two": [(0, 2), (40, 2)],
    "three": [(i, 2) for i in (0, 40, 80)],
    "four": [(i, 2) for i in (0, 40, 80, 120)],
    "three50": [(i, 2) for i in (0, 50, 100)],
}
source = (Path(__file__).resolve().parent / "../pulseguard/pulse.cir").read_text()
prefix = source[:source.index("Vshort ")]
model = source[source.index(".options "):source.index("wrdata ")]
assert prefix.count("C97 pin 0 1152p") == 1


def signal(start, edges):
    value = start
    parts = ["PWL(0", str(start)]
    for t in edges:
        parts.extend([f"{t-.001:.3f}u",str(value),f"{t:.3f}u",str(3-value)])
        value = 3-value
    return " ".join(parts) + ")"


def deck(pf):
    lines = [prefix.replace("1152p", f"{pf}p")]
    offsets = [2130 + d for d in (0, 600, 1010, 1340)]
    lines.append("Vstop lost 0 " + signal(3,offsets))
    lines.append("Vgood good 0 " + signal(3,offsets + [3670,4270]))
    for name, schedule in cases.items():
        cmd = "good" if name == "true" else "lost"
        trigger = "0"
        if schedule:
            edges = [3868.5 + t for t0,w in schedule for t in (t0,t0+w)]
            trigger = "drive" + name
            lines.append(f"V{name} {trigger} 0 " + signal(0,edges))
        lines.append(f"X{name} {cmd} {trigger} {name} pair")
    lines.append(model + "wrdata wave.dat " + " ".join(f"v({key})" for key in cases))
    return "\n".join(lines) + "\nquit\n.endc\n.end\n"


def sample(pf):
    Path("wave.dat").unlink(missing_ok=True)
    Path("trial.cir").write_text(deck(pf))
    with open("diagnostic","w") as log:
        p = subprocess.run(["ngspice","-n","-b","trial.cir"], stdout=log, stderr=log)
    if p.returncode:
        sys.exit(Path("diagnostic").read_text()[-1000:])
    rows = []
    with open("wave.dat") as src:
        assert next(src).split() == ["time", *[f"v({key})" for key in cases]]
        last = None
        for row in src:
            t, *vs = map(float,row.split())
            t *= 1e6
            assert len(vs) == len(cases) and all(0 <= v < 3.05 for v in vs)
            if last is None:
                assert t == 0
                rows.append(vs)
            else:
                old, previous = last
                assert 0 < t-old <= .050001
                at = 10 * len(rows)
                if t >= at - 1e-8:
                    x = (at-old)/(t-old)
                    rows.append([a+x*(b-a) for a,b in zip(previous,vs)])
            last = t,vs
        assert len(rows)==406 and math.isclose(t,4050)
    for name,values in zip(cases,zip(*rows)):
        print(pf,name,*[f"{v:.10f}" for v in values])


for load in (1052,1152):
    sample(load)
