#!/usr/bin/env bash
# Gerbers, drills and front paste from a project directory, with the flags of benchcam/build.sh.
# argv: project-directory new-output-directory  ->  out/fab (11 files), out/front.gtp
set -euo pipefail
export LC_ALL=C TZ=UTC
src=$(cd "$1" && pwd -P)
mkdir "$2"
out=$(cd "$2" && pwd -P)
mkdir "$out/raw" "$out/fab" "$out/project"
cp -R "$src/." "$out/project/"
cd "$out/project"
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts,F.Paste,B.Paste \
    --subtract-soldermask --precision 6 -o "$out/raw/" section.kicad_pcb >"$out/cli.log" 2>&1
kicad-cli pcb export drill --format excellon --drill-origin absolute --excellon-zeros-format decimal \
    --excellon-oval-format route --excellon-units mm --excellon-separate-th -o "$out/raw/" section.kicad_pcb >>"$out/cli.log" 2>&1
# Only volatile KiCad timestamps in comments and attributes are removed.
for path in "$out"/raw/*; do
    case "$path" in
        *.gbrjob | *.gbp) continue ;;
        *.gtp) dest=$out/front.gtp ;;
        *.drl | *.g[1-2] | *.g[bt][los] | *.gm1) dest=$out/fab/${path##*/} ;;
        *) echo "unexpected plot $path" >&2; exit 1 ;;
    esac
    sed -e '/^%TF\.CreationDate,/d' -e '/^G04 Created by KiCad .* date 20/d' \
        -e '/^; #@! TF\.CreationDate,/d' -e '/^; DRILL file KiCad .* date 20/d' "$path" >"$dest"
done
[ "$(ls -1 "$out/fab" | wc -l)" -eq 11 ]
rm -r "$out/project" "$out/raw"
