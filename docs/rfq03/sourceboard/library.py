"""Extract the generated Ctl symbols for this project only. No pin changes."""
from pathlib import Path

assert Path("../.scratch").is_file()
sheet = Path("controller.kicad_sch").read_text()
assert sheet.count("\n (lib_symbols ") == 1
symbols, rest = sheet.split("\n (lib_symbols ")[1].split(")\n (global_label ", 1)
assert symbols.count('(symbol "Ctl:Part_') == rest.count('(symbol (lib_id "Ctl:Part_') == 345
assert symbols.count("(pin passive line ") == 1063
with Path("Ctl.kicad_sym").open("x") as f:
    f.write('(kicad_symbol_lib (version 20231120) (generator "temper_controller")\n')
    f.write(symbols.replace('(symbol "Ctl:Part_', '(symbol "Part_') + "\n)\n")
with Path("sym-lib-table").open("x") as f:
    f.write('(sym_lib_table (version 7)\n'
            '  (lib (name "Ctl") (type "KiCad") (uri "${KIPRJMOD}/Ctl.kicad_sym") (options "") (descr "Local controller parity symbols"))\n)\n')
