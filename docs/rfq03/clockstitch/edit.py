"""Add only the selected through vias in the isolated comparison."""
from pathlib import Path
import runpy
import pcbnew as k
assert Path(".scratch").is_file() and k.GetBuildVersion()=="10.0.4"
path=Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")),True)
api=runpy.run_path("../adapters/items.py")
board=k.LoadBoard(str(path))
tracks=api["inventory"](board)
fixed=api["fixed"](board)
rows=Path("../sites.tsv").read_text().splitlines()
assert len(tracks)==7022 and len(rows)==7
extra=[]
for i,line in enumerate(rows):
    pos=api["vec"](*map(float,line.split()[3:5]))
    uid=f"7a00bf25-a593-460a-8f7c-3e64a70422{i:02d}"
    assert uid not in tracks
    tracks[uid]=("selv_gnd",False,(k.F_Cu,k.B_Cu,300000,600000),api["xy"](pos),api["xy"](pos))
    x,y=line.split()[3:5]
    extra.append(f'(via (at {x} {y}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net "selv_gnd") (uuid "{uid}"))')
# KiCad exposes read-only item IDs. Seed the seven deterministic IDs before loading.
text=path.read_text()
ix=text.index("\n\t(via\n")
path.write_text(text[:ix]+"\n"+"\n".join(extra)+text[ix:])
board=k.LoadBoard(str(path))
# The stale parent pour can change a new via's net during load. Assign only
# the added items before refill, then require the complete saved inventory.
for item in board.GetTracks():
    if api["uid"](item).startswith("7a00bf25-a593-460a-8f7c-3e64a70422"):
        assert isinstance(item,k.PCB_VIA)
        item.SetNet(board.FindNet("selv_gnd"))
assert api["inventory"](board)==tracks
for z in board.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(board).Fill(board.Zones()) and k.SaveBoard(str(path),board)
out=k.LoadBoard(str(path))
assert api["inventory"](out)==tracks and api["fixed"](out)==fixed
assert out.BuildConnectivity()
g=out.GetConnectivity()
g.RecalculateRatsnest()
assert g.GetUnconnectedCount(False)==0
