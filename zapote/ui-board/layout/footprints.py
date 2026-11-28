#!/usr/bin/env python3
"""Write the UI board's project footprints (layout/footprints/Temper_UI.pretty). Deterministic text, no KiCad needed.

CK_KSC2_G_gullwing_6.2x6.2mm  C&K KSC2 series, G (gullwing) terminals. C&K catalogue (LCSC copy of the C&K switch
    catalogue, sha256 ffbad9d7..., evidence/jlc-max-r1/reads/datasheets.json) p. B-52 "KSC Series, G GULLWING, PAD LAYOUT":
    pads 1 mm wide, rows 4 mm apart, 12 mm min outer span, 5.8 mm max inner span -> 3.1 x 1.0 mm pads centred at
    x = +/-4.45, y = +/-2.0. The same drawing's pad-layout schematic joins the two pads of one row and puts the contact
    between the rows, so the two pads of a row carry one number and are an internal jumper
    (`duplicate_pad_numbers_are_jumpers yes`). JLC's footprint for C2798957 (KEY-SMD_4P-L6.2-W6.2-P4.00-LS10.0) has the same
    four pad centres and sizes (evidence/layout/jlc-pads). Body 6.2 x 6.2 mm, actuator 3.5 mm.
Buzzer_GSD9605YB_9.6x9.6mm_SMD  Inghai GSD9605YB-5V2800 (C530415). Lands from JLC's footprint BUZ-SMD_GSD9605YB-5V2800 (the
    spec sheet could not be fetched, DECISIONS U28): two 2.3 x 3.0 mm pads at y = -4.9 (pad 1, "+", JLC prints its "+" beside it)
    and y = +4.9 (pad 2); body 9.6 x 9.6 x 5.0 mm with the chamfered corner of JLC's outline.
usage: python3 layout/footprints.py
"""
from __future__ import annotations

import uuid
from pathlib import Path

LIB = Path(__file__).resolve().parent / "footprints" / "Temper_UI.pretty"


def uid(tag: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "temper-ui-footprints/" + tag))


def line(tag, x0, y0, x1, y1, layer, w):
    return (f'\t(fp_line (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width {w:g}) (type solid)) (layer "{layer}") '
            f'(uuid "{uid(tag)}"))')


def rect(tag, x0, y0, x1, y1, layer, w):
    return (f'\t(fp_rect (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width {w:g}) (type solid)) (fill no) '
            f'(layer "{layer}") (uuid "{uid(tag)}"))')


def props(name, ref_y, val_y, descr, tags):
    return f'''(footprint "{name}"
	(version 20260206)
	(generator "temper_ui_footprints")
	(layer "F.Cu")
	(descr "{descr}")
	(tags "{tags}")
	(property "Reference" "REF**" (at 0 {ref_y:g} 0) (layer "F.SilkS") (uuid "{uid(name + '/ref')}") (effects (font (size 1 1) (thickness 0.15))))
	(property "Value" "{name}" (at 0 {val_y:g} 0) (layer "F.Fab") (uuid "{uid(name + '/val')}") (effects (font (size 1 1) (thickness 0.15))))
	(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name + '/ds')}") (effects (font (size 1.27 1.27) (thickness 0.15))))
	(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name + '/desc')}") (effects (font (size 1.27 1.27) (thickness 0.15))))
	(attr smd)'''


def pad(tag, num, x, y, w, h):
    return (f'\t(pad "{num}" smd roundrect (at {x:g} {y:g}) (size {w:g} {h:g}) (layers "F.Cu" "F.Mask" "F.Paste") '
            f'(roundrect_rratio 0.15) (uuid "{uid(tag)}"))')


def ksc2() -> str:
    n = "CK_KSC2_G_gullwing_6.2x6.2mm"
    o = [props(n, -4.4, 4.4, "C&K KSC2 sealed tact switch, 6.2 x 6.2 mm, H 3.5 mm, G gullwing terminals; land from the C&K "
               "catalogue p. B-52 (KSC common G pad layout); the two pads of a row are one terminal", "C&K KSC2 KSC223G tact SPST"),
         "\t(duplicate_pad_numbers_are_jumpers yes)"]
    b = 3.1
    # silk: body outline clear of the pads (pads span y +/-2.5 at |x| >= 2.9)
    o += [line(n + "/s1", -b, -b, b, -b, "F.SilkS", 0.12), line(n + "/s2", -b, b, b, b, "F.SilkS", 0.12),
          line(n + "/s3", -b, -1.2, -b, 1.2, "F.SilkS", 0.12), line(n + "/s4", b, -1.2, b, 1.2, "F.SilkS", 0.12),
          rect(n + "/fab", -b, -b, b, b, "F.Fab", 0.1),
          f'\t(fp_circle (center 0 0) (end 1.75 0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab") (uuid "{uid(n + "/act")}"))',
          rect(n + "/crt", -6.25, -3.45, 6.25, 3.45, "F.CrtYd", 0.05),
          f'\t(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (uuid "{uid(n + "/fabref")}") (effects (font (size 1 1) (thickness 0.15))))']
    for k, (num, x, y) in enumerate((("1", -4.45, -2.0), ("1", 4.45, -2.0), ("2", -4.45, 2.0), ("2", 4.45, 2.0))):
        o.append(pad(f"{n}/p{k}", num, x, y, 3.1, 1.0))
    o.append("\t(embedded_fonts no)\n)")
    return "\n".join(o) + "\n"


def buzzer() -> str:
    n = "Buzzer_GSD9605YB_9.6x9.6mm_SMD"
    h = 4.8
    o = [props(n, -7.2, 7.2, "Inghai GSD9605YB-5V2800 SMD active electromagnetic buzzer 9.6 x 9.6 x 5.0 mm; lands from JLC's "
               "BUZ-SMD_GSD9605YB-5V2800 (C530415); pad 1 is +", "buzzer GSD9605YB")]
    # fab body with the chamfered corner of JLC's outline (lower left seen from the top)
    pts = [(-h, -h), (h, -h), (h, h), (-2.9, h), (-h, 2.9), (-h, -h)]
    for k, (a, c) in enumerate(zip(pts, pts[1:])):
        o.append(line(f"{n}/f{k}", a[0], a[1], c[0], c[1], "F.Fab", 0.1))
    # silk: body sides between the pads, and a "+" beside pad 1
    o += [line(n + "/s1", -h, -h + 0.0, -h, 2.9, "F.SilkS", 0.12), line(n + "/s2", h, -h, h, h, "F.SilkS", 0.12),
          line(n + "/s3", -h, -h, -1.55, -h, "F.SilkS", 0.12), line(n + "/s4", 1.55, -h, h, -h, "F.SilkS", 0.12),
          line(n + "/s5", -2.9, h, -1.55, h, "F.SilkS", 0.12), line(n + "/s6", 1.55, h, h, h, "F.SilkS", 0.12),
          line(n + "/s7", -h, 2.9, -2.9, h, "F.SilkS", 0.12),
          line(n + "/p1", -2.9, -5.7, -2.9, -4.1, "F.SilkS", 0.15), line(n + "/p2", -3.7, -4.9, -2.1, -4.9, "F.SilkS", 0.15),
          f'\t(fp_circle (center 0 0) (end 1.0 0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab") (uuid "{uid(n + "/port")}"))',
          rect(n + "/crt", -5.05, -6.65, 5.05, 6.65, "F.CrtYd", 0.05),
          f'\t(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (uuid "{uid(n + "/fabref")}") (effects (font (size 1 1) (thickness 0.15))))',
          pad(n + "/pad1", "1", 0, -4.9, 2.3, 3.0), pad(n + "/pad2", "2", 0, 4.9, 2.3, 3.0),
          "\t(embedded_fonts no)\n)"]
    return "\n".join(o) + "\n"


def main() -> None:
    LIB.mkdir(parents=True, exist_ok=True)
    (LIB / "CK_KSC2_G_gullwing_6.2x6.2mm.kicad_mod").write_text(ksc2())
    (LIB / "Buzzer_GSD9605YB_9.6x9.6mm_SMD.kicad_mod").write_text(buzzer())
    print("wrote", sorted(p.name for p in LIB.iterdir()))


if __name__ == "__main__":
    main()
