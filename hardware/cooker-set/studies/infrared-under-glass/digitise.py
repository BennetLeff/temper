"""Read two curves out of published figures. python3 digitise.py > out/glass.txt ; writes glass.json
1. CERAN HighTrans, 3 mm, US5446008 Fig. 7 (measured by the maker): transmission against wavelength.  2. The Zaragoza and Beko error plots."""
import json, numpy as np
from PIL import Image
im = np.array(Image.open("src/pat/US5446008-drawings-page-8.png").convert("L")); s = im.shape[1] / 1582 # page is rotated: wavelength runs up the page, transmission to the left
dark = im < 128
# axes, in pixels of the 1582-wide view: 500 nm at y 1903, 6000 nm at y 428; 0 % at x 1203 (500 nm) to 1196 (6000 nm), 100 % at 211
yw = lambda w: (1903 - (w - 500) * (1903 - 428) / 5500) * s; x0 = lambda w: (1203 - 7 * (w - 500) / 5500) * s; per = (1203 - 211) / 100 * s
def runs(w):
    y = int(round(yw(w))); a = int(x0(w)); row = dark[y, int(205 * s):a - 5]; x = np.flatnonzero(row) + int(205 * s); g = np.split(x, np.flatnonzero(np.diff(x) > 3) + 1) if x.size else []
    return [(a - v.mean()) / per for v in g if v.size]
W, T = [], []
for w in range(1000, 5000, 20):
    r = runs(w); r = [v for v in r if (1.4 if 2760 < w < 3000 else 2.7 if w < 4400 else 0) <= v < 100]   # under 2.7 %: the axis and its tick marks
    W.append(w); T.append(min(r) if r else np.nan) # the lower line is HighTrans
W, T = np.array(W), np.array(T); T = np.where((W > 4700), 0, T); ok = np.isfinite(T); T = np.interp(W, W[ok], T[ok]) / 100
print("CERAN HighTrans, 3 mm, read from US5446008 Fig. 7, and the same at 4 mm (Beer-Lambert, 4 % lost at each face)")
r = .04; # one face
def tint(t):  # internal transmission from the total one with repeated reflections
    k = np.linspace(0, 1, 4001); f = (1 - r) ** 2 * k / (1 - r * r * k * k); return np.interp(t, f, k)
K = tint(T); a = -np.log(np.maximum(K, 1e-5)) / 3 # per mm
t4 = lambda d: (1 - r) ** 2 * np.exp(-a * d) / (1 - r * r * np.exp(-2 * a * d))
for w in (1600, 2000, 2200, 2600, 2900, 3200, 3400, 3500, 3600, 3700, 3800, 3900, 4000, 4100, 4200, 4300, 4400, 4600): i = np.argmin(abs(W - w)); print(f"  {w} nm: 3 mm {100*T[i]:5.1f} %   4 mm {100*t4(4)[i]:5.1f} %   5 mm {100*t4(5)[i]:5.1f} %   absorbed (= its own glow) at 4 mm {100*(1-t4(4)[i]-2*r):5.1f} %")
i = np.argmin(abs(W - 3700)); print(f"check: SCHOTT's table in US11267748 gives 44 to 56 % at 3700 nm and 4 mm for 40-odd tints, usual black ones 51 to 52 %. Here: {100*t4(4)[i]:.1f} %")
json.dump(dict(nm=W.tolist(), alpha_per_mm=a.tolist(), face=r), open("glass.json", "w"))
