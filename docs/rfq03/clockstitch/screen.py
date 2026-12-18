"""Use KiCad's own filled polygons as a second site filter."""
import sys
from pathlib import Path
import pcbnew as k
assert k.GetBuildVersion()=="10.0.4" and Path(".scratch").is_file()
b=k.LoadBoard(sys.argv[1])
zones=[]
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname()=="selv_gnd":
        continue
    for l in (k.F_Cu,k.In2_Cu,k.In3_Cu,k.B_Cu):
        if z.IsOnLayer(l):
            f=k.SHAPE_POLY_SET(z.GetFilledPolysList(l))
            f.Unfracture()
            f.Inflate(550000,k.CORNER_STRATEGY_ROUND_ALL_CORNERS,1000)
            zones.append((z.GetNetname(),f))
for row in Path("options.tsv").read_text().splitlines():
    pt=k.VECTOR2I(*[round(float(v)*1e6) for v in row.split()[3:5]])
    print(row,",".join(n for n,f in zones if f.Contains(pt)) or "-",sep="\t")
