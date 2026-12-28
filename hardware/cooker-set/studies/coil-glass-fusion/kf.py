"""The tuned filter on fresh cooks. python3 kf.py TEST.npz   (settings: data/tf_b.json for b, data/tf_d.json for c d e f; found on seed 3)"""
import sys, json
from tunefilter import *
from learn import phases, score, HEAD
CFG = {w: json.load(open(f"data/tf_{'b' if w == 'b' else 'd'}.json"))[0][1] for w in "bcdef"}; NM = dict(b="b glass+power", c="c glass+power+R", d="d glass+power+R+L", e="e d, pan known", f="f R+L+power, pan known, no glass")
KS = (1.127, 1.175)                                                             # fixed correction of the glass sensor, fitted on seed 3 (fitk)
def fitk(d):
    o = []
    for hi in (0, 1): s = d["high"].astype(int) == hi; _, ho = phases(d["mid"][:, s], d["set"][s]); o.append(float(np.median(((d["mid"][:, s] - 25) / (d["ts"][:, s] - 25))[ho])))
    return o
if __name__ == "__main__":
    te = dict(np.load(sys.argv[1])); ks = fitk(dict(np.load("data/tune.npz"))); he, ho = phases(te["mid"], te["set"]); print("fixed correction from seed 3:", np.round(ks, 3)); print(HEAD)
    est = {"raw glass": (te["ts"], None), "a glass x fixed factor": (25 + (te["ts"] - 25) * np.where(te["high"] > 0, ks[1], ks[0]), None)}
    for w in "bcdef": est[NM[w]] = play(te, make(len(te["set"]), te["ts0"], w, CFG[w], te))
    for hi in (0, 1):
        for ph, mk in (("heating", he), ("holding", ho)):
            for nm, (E, S) in est.items():
                s = te["high"].astype(int) == hi; w = 2 * S if S is not None else np.full_like(E, np.nan); v = score(te["mid"][:, s], E[:, s], (E - w)[:, s], (E + w)[:, s], mk[:, s]); print(f"  {'150-250' if hi else ' 60-95 '} {ph}  {nm:34s} {v[0]:5.1f} {v[1]:5.1f} {v[2]:5.1f} | {v[3]:5.1f} {v[4]:5.1f} {v[5]:5.1f} | " + (f"{v[6]:5.1f} {v[7]:4.0f} % {v[8]:4.1f} %" if S is not None else "-"), flush=True)
