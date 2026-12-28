#!/usr/bin/env python3
"""Pictures of the box (VTK). render.py <folder>: closed.png, open.png (top raised beside), inside.png. Needs box.py's files only for printed parts; the rest is built."""
import sys, os
sys.dont_write_bytecode = True
import numpy as np, pyvista as pv
import box as M, dims as D
pv.OFF_SCREEN = True
out = sys.argv[1]
c, p, b = M.assembly()
COL = {"glass": "#15181c", "deck": "#4a4f55", "lens": "#0c1a26", "knob": "#d9dcdf", "knob_ring": "#30343a", "base": "#b9c77a", "jet_plate": "#c3cf8c", "lining": "#cfe8f5", "shield": "#b9bec4", "cover": "#c3cf8c",
       "coil_former": "#d3c27c", "winding": "#b8733a", "heatsink": "#9aa1a8", "sink_plate": "#8b9299", "mica": "#d9d2b0", "silicone": "#aa3333", "display": "#112233", "inlet": "#111111", "skirt": "#7d8894", "rail": "#2b2f34", "knob_plug": "#30343a", "button_seal": "#6a7076", "button_1": "#c9ccd0", "button_2": "#c9ccd0", "button_3": "#c9ccd0"}
TOPS = {"deck", "glass", "silicone", "mica", "lens", "jet_plate", "hang_screws", "sensor_dish", "sensor_sponge", "pan_sensor", "air_duct", "coil_former", "winding", "display", "board_panel", "board_tab", "tab_bracket", "thermo_coil", "rear_sill", "deck_foam", "rear_foam", "side_foam", "knob", "knob_ring", "knob_plug", "magnet", "lug_J2", "lug_J5"}
istop = lambda n: n in TOPS or n.startswith(("seat_", "bar_", "earth_strip_", "earth_screw", "spacer_", "panel_post", "button_", "rail_"))
TRAY = {"lining", "shield", "cover", "skirt", "drip_rim", "coil_duct", "earth_stud", "drain_pipe_1", "drain_pipe_2", "drain_pipe_3", "post_block_J2", "post_block_J5", "post_fence_J2", "post_fence_J5", "post_pads"}


def colour(n):
    if n in COL: return COL[n]
    if n.startswith("rail"): return "#2b2f34"
    if n.startswith("wall"): return "#3a3f46"
    if n.startswith("board_") and "fan" not in n and "stand" not in n: return "#1f6b3a"
    if "fan" in n: return "#222222"
    if n.startswith("seat"): return "#c3cf8c"
    if n in p: return "#e08a3c"
    return "#c9a227" if n.startswith(("post_", "lug_")) else "#dddddd"


import time; T = time.time()
mesh = {}
import tempfile
import build123d as bd
with tempfile.TemporaryDirectory() as t:
    for n, s in {**c, **p, **b}.items():
        f = os.path.join(t, n + ".stl")
        bd.export_stl(s if not isinstance(s, list) else bd.Compound(s), f, tolerance=0.2, angular_tolerance=0.5)
        mesh[n] = pv.read(f)
print("meshed", round(time.time() - T), "s", flush=True)


def shot(name, show, move, cam, look, zoom=1.0):
    pl = pv.Plotter(window_size=(1500, 1050), lighting="light kit"); pl.set_background("white")
    for n, m in mesh.items():
        if show(n):
            pl.add_mesh(m.translate(move(n), inplace=False), color=colour(n), smooth_shading=False)
    pl.camera_position = [cam, look, (0, 0, 1)]
    pl.enable_anti_aliasing("fxaa"); pl.camera.zoom(zoom)
    pl.screenshot(os.path.join(out, name)); pl.close()


shot("closed.png", lambda n: True, lambda n: (0, 0, 0), (560, -760, 620), (111, 115, 40))
shot("rear.png", lambda n: True, lambda n: (0, 0, 0), (-430, 960, 420), (111, 115, 45))
shot("open.png", lambda n: True, lambda n: (0, 0, 330) if istop(n) else (0, 0, 150) if n in TRAY else (0, 0, 0), (700, -900, 760), (111, 115, 200))
shot("inside.png", lambda n: not istop(n) and n not in TRAY, lambda n: (0, 0, 0), (300, -520, 780), (111, 115, 10))


def cut(name, n0, at, cam, look, zoom, up=(0, 0, 1)):
    """The box cut open, what lies on the camera's side taken away."""
    pl = pv.Plotter(window_size=(1500, 1050), lighting="light kit"); pl.set_background("white")
    for n, m in mesh.items():
        q = m.clip_closed_surface(normal=n0, origin=at) if m.is_manifold else m.clip(normal=n0, origin=at, invert=False)
        if q.n_points:
            pl.add_mesh(q, color={"rear_foam": "#d04a9b", "side_foam": "#d04a9b", "deck_foam": "#d04a9b", "button_seal": "#d04a9b", "tray_stacks": "#f4f4f4", "tray_posts": "#f4f4f4"}.get(n, colour(n)), smooth_shading=False)
    pl.camera_position = [cam, look, up]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = zoom; pl.screenshot(os.path.join(out, name)); pl.close()


cut("cut_rear.png", (1, 0, 0), (100, 0, 0), (-400, 285, 82), (100, 285, 82), 30)                     # the coil's outlet at the rear, seen from the left: sill, foam, wall
cut("cut_drain.png", (1, 0, 0), (197.5, 0, 0), (-300, 60, 40), (197.5, 60, 40), 62)                 # the two front drains, seen from the left
cut("cut_inlet.png", (-1, 0, 0), (-37, 0, 0), (400, 310, 100), (-37, 310, 100), 14)                  # over the mains inlet, seen from the right: rail, trough, apron, the foam in the deck's step
cut("cut_vanes.png", (0, 0, -1), (0, 0, 43), (94, -45, 400), (94, -45, 43), 42, (0, 1, 0))          # the right fan's intake from above, front at the bottom: vanes, dam, fan
shot("under_top.png", istop, lambda n: (0, 0, 0), (480, -620, -420), (111, 115, 90))
