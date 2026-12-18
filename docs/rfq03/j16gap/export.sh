#!/bin/sh
set -eu
kicad-cli pcb export gerbers -l F.Cu,B.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,F.Mask,B.Mask,F.Paste,B.Paste -o plots/ controller.kicad_pcb >plots.log 2>&1
kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o plots/ controller.kicad_pcb >>plots.log 2>&1
kicad-cli sch export netlist --format kicadxml -o endpoints.xml controller.kicad_sch >net.log 2>&1
