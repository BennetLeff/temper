"""Summary of `seeds ring|plate` with SEED=1..5: python3 seeds.py FILE..."""
import re
import sys

full, cut, dead, cold = [], 0, 0, 0
for name in sys.argv[1:]:
    with open(name) as f:
        for line in f:
            if "full=" not in line:
                continue
            full.append(int(re.search(r"full=(-?\d+)", line)[1]))
            cut += int(re.search(r"spent=(\d+)", line)[1]) > 0
            cold += int(re.search(r"boil=(\d+)", line)[1]) == 0
            dead += "dead=1" in line
full.sort()
print(f"{len(full)} cooks: {cut} cut before the boil, {dead} ended, {cold} never boil; full power after {full[len(full) // 2]} s (median), {full[-1]} at most")
