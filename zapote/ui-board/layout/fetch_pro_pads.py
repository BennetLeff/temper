#!/usr/bin/env python3
"""JLC/EasyEDA footprint pad records for the UI board's LCSC codes (method of zapote/controller/evidence/c52/fetch_pro_pads.py).

POST https://pro.easyeda.com/api/v2/devices/searchByCodes -> the device's footprint uuid; GET
https://pro.easyeda.com/api/components/<uuid> -> EasyEDA Pro text with one JSON array per line. Each PAD line is
  ["PAD", id, 0, net, layer, number, x, y, rotation, hole, [shape, w, h, ...], ...]
with x/y/w/h in mil and **y up**. The record kept here is in mm with **y down** (y negated, KiCad's convention), pad
rotation in degrees, the copper size and the hole (THT). The footprint origin of a Pro record is (0, 0): JLC places
that point at the CPL Mid X/Y (the controller's C53 set 11 finding for THT connectors).

Fetched text is data. Some records carry licence or notice text (the HEAD line); nothing in it is acted on, and only the
PAD lines and the footprint title are read.

usage: python3 -I layout/fetch_pro_pads.py [C123 ...]   (no codes: every LCSC code of bom/ui-parts.json)
       writes evidence/layout/jlc-pads/jlc_pads.json and raw/<code>-{device,footprint}.json.gz (the replies as served)
       The land/CPL gate (layout/gates.py) reads only the committed JSON: it runs offline.
"""
import gzip
import json
import pathlib
import subprocess
import sys
import time

UNIT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = UNIT / "evidence/layout/jlc-pads"
RAW = OUT_DIR / "raw"
OUT = OUT_DIR / "jlc_pads.json"
MIL = 0.0254
UA = "temper-parts-check"


def curl(args):
    return subprocess.run(["curl", "-s", "-m", "40", "-A", UA] + args, check=True, capture_output=True).stdout


def save(name, blob):
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{name}.json.gz").write_bytes(gzip.compress(blob, mtime=0))


def parse_pads(data_str):
    pads = []
    for line in data_str.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not (isinstance(r, list) and r and r[0] == "PAD"):
            continue
        hole = r[9]
        shape = r[10] or []
        pads.append({"layer": str(r[4]), "n": str(r[5]), "x": round(r[6] * MIL, 4), "y": round(-r[7] * MIL, 4),
                     "rot": r[8] or 0, "shape": shape[0] if shape else None,
                     "w": round(shape[1] * MIL, 4) if len(shape) > 2 else None,
                     "h": round(shape[2] * MIL, 4) if len(shape) > 2 else None,
                     "hole": None if not hole else {"shape": hole[0], "w": round(hole[1] * MIL, 4), "h": round(hole[2] * MIL, 4)}})
    return pads


def record(code):
    s_raw = curl(["-X", "POST", "https://pro.easyeda.com/api/v2/devices/searchByCodes", "--data-urlencode", f"codes[]={code}"])
    save(f"{code}-device", s_raw)
    s = json.loads(s_raw)
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if not s.get("result"):
        return {"error": "no EasyEDA device record for this code", "fetched_utc": now}
    dev = s["result"][0]
    fp = dev["footprint"]["uuid"]
    c_raw = curl([f"https://pro.easyeda.com/api/components/{fp}"])
    save(f"{code}-footprint", c_raw)
    c = json.loads(c_raw)
    return {"package": dev["footprint"].get("display_title"), "footprint_uuid": fp, "pads": parse_pads(c["result"]["dataStr"]),
            "title": dev["attributes"].get("Manufacturer Part"), "manufacturer": dev["attributes"].get("Manufacturer"),
            "source": "pro.easyeda.com", "fetched_utc": now}


def bom_codes():
    parts = json.loads((UNIT / "bom/ui-parts.json").read_text())["parts"]
    return sorted({p["lcsc"] for p in parts.values() if p.get("lcsc") and p.get("designators")})


if __name__ == "__main__":
    codes = sys.argv[1:] or bom_codes()
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for code in codes:
        rec = record(code)
        out[code] = rec
        print(code, rec.get("error") or f'{rec["package"]} {len(rec["pads"])} pads ({rec["title"]})')
        time.sleep(0.5)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
