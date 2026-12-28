import ctypes, numpy as np, os
HERE = os.path.dirname(os.path.abspath(__file__)); D = ctypes.c_double; I = ctypes.c_int
L = ctypes.CDLL(os.path.join(HERE, "sim.so")); PD = np.ctypeslib.ndpointer(np.float64, flags="C")
L.s_init.argtypes = [I, I, PD, PD, ctypes.c_uint]; L.s_run.argtypes = [I, PD, D, PD]; L.s_read.argtypes = [I, PD]
L.s_set.argtypes = [I, I, D]; L.s_zhf.argtypes = [I] + [D] * 6; L.s_glass.argtypes = [I] * 3; L.s_glass.restype = D
MID, HOT, EM, AREA, BULK, FLAT, BEAD, CAV, PW, WATER, ZTS, ZPW, TOP = range(13)
class Plants:   # up to 256 pans at once; one object per process
    def __init__(s, n): s.n = n; s.o = np.zeros((n, 13))
    def init(s, i, model, k, a, seed): L.s_init(i, model, np.asarray(k, float), np.asarray(a, float), int(seed))
    def read(s): L.s_read(s.n, s.o); return s.o
    def run(s, pct, sec=1.0): L.s_run(s.n, np.ascontiguousarray(pct, float), sec, s.o); return s.o
    def set(s, i, what, v): L.s_set(i, {"gap": 0, "water": 1, "oil": 2, "food": 3, "bulk": 4, "pan": 5}[what], float(v))
    def zhf(s, i, *a): L.s_zhf(i, *a)
