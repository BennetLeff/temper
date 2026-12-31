#!/usr/bin/env python3
"""capform.png: section through the cap form as put together, disc in place, and the pin gauge setting the pin. ~/.local/share/temper/cadenv/bin/python capform.py"""
import os, sys, tempfile
import build123d as bd, pyvista as pv
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import sensor as S
pv.OFF_SCREEN = True; T = tempfile.mkdtemp(); J = S.jigs(); up = lambda s, z: bd.Pos(0, 0, z) * s
def add(p, s, c, n): k = s - bd.Pos(0, -50, 0) * bd.Box(200, 100, 200); f = f"{T}/{n}.stl"; bd.export_stl(k, f, tolerance=.01, angular_tolerance=.1); p.add_mesh(pv.read(f), color=c, ambient=.35, diffuse=.7)
def label(p, t, at): p.add_point_labels([at], [t], font_size=22, shape_color="white", shape_opacity=.85, text_color="black", show_points=True, point_size=9, always_visible=True)
p = pv.Plotter(window_size=(1900, 1000), shape=(1, 2)); pin = S.cyl(4, -8, S.PINTOP)
p.subplot(0, 0); add(p, J["cap_form"], "#9db4cf", "form"); add(p, pin, "#5b6470", "pin"); add(p, S.cyl(4.5, S.PINTOP, S.PINTOP + S.T), "#c8362c", "disc"); add(p, J["cap_collar"], "#8fc9a8", "collar"); add(p, up(J["cap_presser"], S.PINTOP + S.T), "#d8c9a0", "presser")
for t, at in (("collar", (6.2, -1, 15)), ("titanium disc", (1.5, -1, S.PINTOP + .06)), ("steel pin, glued in", (0, -1, 3)), ("form", (11, -1, 2)), ("presser", (0, -1, 16))): label(p, t, at)
p.camera_position = [(0, -100, 10.5), (0, 0, 10.5), (0, 0, 1)]; p.camera.parallel_projection = True; p.camera.parallel_scale = 13
p.subplot(0, 1); add(p, J["cap_form"], "#9db4cf", "form2"); add(p, pin, "#5b6470", "pin2"); add(p, J["pin_gauge"], "#e0a94a", "gauge")
for t, at in (("pin gauge: its boss stops the pin", (-9, -1, 13.5)), ("steel pin", (0, -1, 3)), ("form", (11, -1, 2))): label(p, t, at)
p.camera_position = [(0, -100, 4), (0, 0, 4), (0, 0, 1)]; p.camera.parallel_projection = True; p.camera.parallel_scale = 17
p.set_background("#e9ecef", all_renderers=True); p.enable_anti_aliasing("ssaa"); p.screenshot(HERE + "/capform.png")
