"""Negative controls: save a board with one deliberate fault. argv: in out kind (KiCad python)"""

import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
if sys.argv[3] == "move":  # a part outside every intended box
    f = b.FindFootprintByReference("C10")
    f.SetPosition(p.VECTOR2I(f.GetPosition().x + p.FromMM(0.1), f.GetPosition().y))
else:  # "swap": C75's two pads exchange nets
    a, c = b.FindFootprintByReference("C75").Pads()
    first, second = a.GetNet(), c.GetNet()
    a.SetNet(second)
    c.SetNet(first)
assert p.SaveBoard(sys.argv[2], b)
