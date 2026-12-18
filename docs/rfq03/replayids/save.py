"""Let the same KiCad build serialize the restored UUIDs without changing any geometry."""
from pathlib import Path
import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
board = k.LoadBoard(str(Path("ordered.kicad_pcb").resolve()))
assert k.SaveBoard(str(path), board)
