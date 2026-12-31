#!/usr/bin/env python3
"""section.png, jigs.png and crimps.png from sensor.py. ~/.local/share/temper/cadenv/bin/python picture.py"""
import math, os, sys, tempfile
import build123d as bd, pyvista as pv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import sensor as S
pv.OFF_SCREEN = True; T = tempfile.mkdtemp()
COL = dict(cap="#c9ccd1", ring_R="#c0392b", bead_at="#e06a55", chip="#ffffff", leads="#e8c04a", joints="#888888", film="#e09a20", mica="#b99a5b", stem="#d8c9a0", head="#c7b27c", ring_s="#4a6fa5", shell="#5b6470", key="#3c4a5a", lid="#3c4a5a", spring="#9aa0a6", blanket="#f0e6d8", lip="#d98c7a", contact="#2e7d4f", washers="#2e7d4f", rim="#202020", bead_p="#e06a55", plate="#e06a55", cable="#7a4fa0", splices="#7a4fa0", wires="#b08ad0", cement="#9fd3c7")
def mesh(s, n="m"): f = f"{T}/{n}.stl"; bd.export_stl(s, f, tolerance=.01, angular_tolerance=.1); return pv.read(f)
def cut(s): k = s - bd.Pos(0, -50, 0) * bd.Box(200, 100, 200); return k
p = pv.Plotter(window_size=(1600, 1300)); q = S.parts(0.0); q["glass"] = bd.Pos(0, 0, 2) * bd.Box(76, 76, 4) - S.cyl(9, -1, 5); q["jet plate"] = bd.Pos(0, 0, -14.6) * bd.Box(76, 76, 3.2) - S.cyl(19.2, -20, -10)
for n, s in q.items():
    k = cut(s)
    if not k.solids(): continue
    c = "#26313d" if n == "glass" else "#8fae8b" if n == "jet plate" else next(v for a, v in COL.items() if n.startswith(a)); p.add_mesh(mesh(k), color=c, ambient=.35, diffuse=.75, specular=.1)
for t, at in (("titanium cap, 1.0 over the glass", (0, -1, 5.2)), ("cast silicone ring", (6.8, -1, 2.2)), ("glass 4.0", (25, -1, 2)), ("PEEK stem, from 8 mm rod", (0, -1, -3)), ("aerogel", (-6.6, -1, 0.5)), ("PEEK head", (-13, -1, -8.7)), ("spring", (3, -1, -19)), ("jet plate", (28, -1, -14.6)), ("nylon shell", (-17, -1, -13)), ("lid", (0, -1, -29.6))): p.add_point_labels([at], [t], font_size=22, shape_color="white", shape_opacity=.8, text_color="black", show_points=False, always_visible=True)
p.set_background("#e9ecef"); p.camera_position = [(12, -110, 22), (0, 0, -12), (0, 0, 1)]; p.camera.zoom(1.25); p.enable_anti_aliasing("ssaa"); p.screenshot(HERE + "/section.png"); p.close()
p = pv.Plotter(window_size=(1600, 1000)); J = S.jigs(); at = dict(cap_form=(-75, 40), cap_collar=(-48, 40), cap_presser=(-30, 40), pin_gauge=(-115, 85), push_guide=(-30, 100), chip_jig=(-5, 40), chip_weight=(22, 40), lap_jig=(48, 40), lap_presser=(78, 40), fillet_stand=(100, 40), cast_frame=(-85, -70), locator=(35, -8), glue_jig=(105, -8), ring_keeper=(150, -8), shim_template=(150, 40), stop_block=(125, 40), leak_cup=(125, -95), bench_plate=(55, -120), centre_plug=(170, -50))
for n, (x, y) in at.items():
    s = J[n]; s = bd.Rot(180, 0, 0) * s if n in ("glue_jig", "locator", "lap_presser", "cap_presser", "pin_gauge", "push_guide", "cap_collar") else s; b = s.bounding_box(); s = bd.Pos(x - (b.min.X + b.max.X) / 2, y, -b.min.Z) * s
    p.add_mesh(mesh(s), color="#6f8fb8", ambient=.3); p.add_point_labels([(x, y - s.bounding_box().size.Y / 2 - 6, 0)], [n], font_size=20, shape_opacity=.7, shape_color="white", text_color="black", show_points=False, always_visible=True)
p.set_background("#e9ecef"); p.camera_position = [(15, -260, 220), (15, -30, 0), (0, 0, 1)]; p.camera.zoom(.62); p.enable_anti_aliasing("ssaa"); p.screenshot(HERE + "/jigs.png")
p = pv.Plotter(window_size=(1300, 1000)); q = S.parts(0.)                      # the cap from below, without stem and wires: how the crimps lie
for n, c in dict(cap_Ti2="#c9ccd1", chip_Pt100="#ffffff", chip_Pt1000="#dddddd", leads_Pt100="#e8c04a", leads_Pt1000="#4a90d9", joints_Pt100="#a05050", joints_Pt1000="#508050", film_under_leads="#e09a20", mica_bar="#b99a5b").items(): p.add_mesh(mesh(q[n]), color=c, ambient=.3)
p.set_background("#e9ecef"); p.add_text("From below. Red: crimps of the Pt100; green: of the Pt1000; orange: film", font_size=14, color="black"); p.camera_position = [(1.2, 0, -14), (1.2, 0, 5), (0, 1, 0)]; p.camera.zoom(1.9); p.screenshot(HERE + "/crimps.png")
