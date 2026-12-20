"""Read controller Edge.Cuts support holes from KiCad."""
import pcbnew as p

board = p.LoadBoard("board/controller.kicad_pcb")
for d in board.GetDrawings():
    if d.GetLayer() == p.Edge_Cuts and isinstance(d, p.PCB_SHAPE) and d.GetShape() == p.SHAPE_T_CIRCLE:
        print(d.GetCenter().x / 1e6, d.GetCenter().y / 1e6, d.GetRadius() / 1e6)
