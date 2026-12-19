"""Mirror the sheet's passive symbols and pinned R8 footprints for offline KiCad."""
from pathlib import Path
import shutil
import sys

owner, out = map(Path, sys.argv[1:])
r8 = owner / "evidence/c53-order/standard-vias/board"
sheet = (out / "controller.kicad_sch").read_text()
lib = sheet.split(" (lib_symbols ",1)[1].split(")\n (global_label",1)[0]
assert lib.count('(symbol "Ctl:') == (369 if "J4-J CONTROLLER STUDY ONLY" in sheet else 351)
(out / "Ctl.kicad_sym").write_text(
    '(kicad_symbol_lib (version 20231120) (generator "temper_controller")\n'
    + lib.replace('(symbol "Ctl:', '(symbol "') + ')\n')
(out / "sym-lib-table").write_text(
    '(sym_lib_table (version 7)\n  (lib (name "Ctl") (type "KiCad")'
    ' (uri "\x24{KIPRJMOD}/Ctl.kicad_sym") (options "") (descr "Parity symbols")))\n')
shutil.copy(r8 / "fp-lib-table", out)
shutil.copytree(r8 / "libs", out / "libs", ignore=shutil.ignore_patterns(".DS_Store"))
(out / "controller.kicad_pro").write_text('{}\n')
