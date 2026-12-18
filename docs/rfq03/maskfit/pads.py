"""Read physical pad stacks from U193 and the disposable mask trial."""

from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
print("board\tpad\tnet\tx_nm\ty_nm\twidth_nm\theight_nm\tdrill_nm\tfront_mask_nm\trear_mask_nm")
for label, root in [("U193", "../register"), ("trial", ".")]:
    b = k.LoadBoard(str(Path(root, "balanced/controller.kicad_pcb").resolve()))
    for ref in ("J12", "J7"):
        part = b.FindFootprintByReference(ref)
        assert not part.IsFlipped() and part.GetOrientationDegrees() == 0
        for p in sorted(part.Pads(), key=lambda p: int(p.GetNumber())):
            assert p.GetAttribute() == k.PAD_ATTRIB_PTH
            assert p.IsOnLayer(k.F_Mask) and p.IsOnLayer(k.B_Mask)
            assert not p.IsOnLayer(k.F_Paste) and not p.IsOnLayer(k.B_Paste)
            assert p.GetSize(k.F_Cu) == p.GetSize(k.B_Cu)
            assert p.GetDrillSize().x == p.GetDrillSize().y
            if p.GetNumber() == "2":
                assert p.GetShape(k.B_Cu) == p.GetShape(k.F_Cu) == k.PAD_SHAPE_OVAL
                assert p.GetOrientationDegrees() == 0 and p.GetOffset(k.B_Cu) == k.VECTOR2I(0, 0)
            xy, wh = p.GetPosition(), p.GetSize(k.B_Cu)
            print(
                label,
                ref + "." + p.GetNumber(),
                p.GetNetname(),
                xy.x,
                xy.y,
                wh.x,
                wh.y,
                p.GetDrillSize().x,
                p.GetSolderMaskExpansion(k.F_Mask),
                p.GetSolderMaskExpansion(k.B_Mask),
                sep="\t",
            )
