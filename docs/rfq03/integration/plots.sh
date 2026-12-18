#!/bin/sh
# Fabrication comparisons stay in check.sh's temporary directory.
set -eu
: "${mfg:?}" "${ord:?}" "${here:?}"
cd "${tmp:?run check.sh}"
unzip -q "$mfg/fab/native-21-gerbers.zip" -d archive
for d in legend route; do
    mkdir "$d"
    cp section/section.kicad_pcb section/section.kicad_pro "$d/"
done
(cd legend && patch -s -p1 -F0 -i "$ord/pilot-r5/legend/reference-only.patch")
(cd route && patch -s -p1 -F0 -i "$here/../routing/wider.patch")
shasum -a256 --quiet -c - <<'HASHES'
ab03213d1cde2a02e702e24706eb9a478e9955b88c094d3fa0b7b44fd11ab16f  legend/section.kicad_pcb
a6b621588a6086f8a8891a7698751f949546f15fb732d9d4152e03cbd623d8bc  route/section.kicad_pcb
HASHES
layers=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts
plot() {
    mkdir "$1/plots"
    kicad-cli pcb export gerbers --output "$1/plots/" --layers "$2" \
        --subtract-soldermask "$1/section.kicad_pcb" >> plots.log
}
plot legend F.Silkscreen,B.Silkscreen
plot route B.Cu
plot rebuilt "$layers"
kicad-cli pcb export drill --output rebuilt/plots/ --format excellon --excellon-units mm \
    --excellon-separate-th --generate-map --map-format gerberx2 rebuilt/section.kicad_pcb >> plots.log
normalize() {
    case "$1" in
        *.gbrjob) jq -S 'del(.Header.CreationDate)' "$1" ;;
        *) sed -E '/^%TF\.CreationDate,/d; /^G04 Created by KiCad .* date /d; /^; DRILL file KiCad .* date /d; /^; #@! TF\.CreationDate,/d' "$1" ;;
    esac
}
set -- rebuilt/plots/section-*
test "$#" = 16
set -- archive/section-*
test "$#" = 16
for path do
    f=$(basename "$path")
    normalize "$path" > original
    normalize "rebuilt/plots/$f" > current
    case "$f" in
        section-F_Silkscreen.gto|section-B_Silkscreen.gbo) source=legend ;;
        section-B_Cu.gbl) source=route ;;
        *) cmp original current; continue ;;
    esac
    normalize "$source/plots/$f" > control
    cmp control current
    if cmp -s original current; then echo "Expected $f to change" >&2; exit 1; fi
    echo "$f matches the $source-only control"
done
echo '16 fabrication outputs checked. Only bottom copper and the two legends changed.'
