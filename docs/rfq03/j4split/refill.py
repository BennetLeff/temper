import pcbnew as k
from pathlib import Path
path=Path("controller.kicad_pcb").resolve()
assert Path('.scratch').is_file() and k.GetBuildVersion()=="10.0.4"
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")),True)
b=k.LoadBoard(str(path))
for z in b.Zones():
 if not z.GetIsRuleArea():z.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path),b)
