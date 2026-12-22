"""Board pads to JSON. KiCad's Python. argv: board.kicad_pcb out.json"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
json.dump({f.GetReference(): [[p.GetNumber(), p.GetPosition().x / 1e6, -p.GetPosition().y / 1e6] for p in f.Pads() if p.GetNumber()] for f in b.GetFootprints()}, open(sys.argv[2], "w"))
