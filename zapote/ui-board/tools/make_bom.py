#!/usr/bin/env python3
"""Build bom/ui-parts.json and bom/ui-parts.csv for the UI board.

The part table below is the single source of the non-netlist facts (LCSC code, role, datasheet
basis). Designators and footprints come from frozen/default.net + resolved-components.json.
Stock, JLC library type (basic / extended) and price come from a read-only query of the public
JLCPCB parts search (one POST per part, no login, nothing ordered):

  python3 tools/make_bom.py --refresh   # query JLC, rewrite the JSON and CSV
  python3 tools/make_bom.py             # rewrite the CSV from the committed JSON + netlist

The CSV is in the JLCPCB assembly BOM layout (Comment, Designator, Footprint, LCSC Part #) with
extra columns after those four.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from netlist import attach_resolved, read_netlist  # noqa: E402

UNIT = Path(__file__).resolve().parents[1]
API = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"

# mpn -> facts. Every part has an LCSC code (jlc-max-r1: the tact is a Global Sourcing line, `sourcing`); none is hand-fitted.
PARTS: dict[str, dict] = {
    "B12B-XH-A(LF)(SN)": dict(lcsc="C158027", role="J7: UI bus to the controller (same part as the controller's J7)",
        basis="JST eXH catalogue p.1-2 (7.0 mm body, 9.8 mm mated); controller bom/controller-parts.json"),
    "SM10B-SRSS-TB(LF)(SN)": dict(lcsc="C160409", role="J8 (UI board) and J9 (sensor tab): 10-way JST SH harness headers",
        basis="JST SH series; LCSC listing (1.00 mm, side entry SMD); the drawing was not fetched, the envelope in the floorplan is [UNVERIFIED]"),
    "PH2.54-1X20P-H25": dict(lcsc="C42431804", role="J3: 1x20 2.54 mm male header; the owner solders the OLED module onto it (owner 2026-11-28, DECISIONS U34)",
        basis="Newhaven rev. 7 p.4 (recommended header 1x20 2.54 mm; module 20 x Ø1.0 PTH); JLC record read 2026-11-28 "
              "(evidence/l1-fix/j3-search/detail_C42431804.json.gz): insulator 2.5 mm, mating pin 6 mm, tail 3 mm; "
              "JLC footprint HDR-TH_20P-P2.54-V-M_4 (20 pads, evidence/layout/jlc-pads)",
        alternates=[dict(lcsc="C2905493", mpn="KH-2.54PH180-1X20P-L11.5", note="same 2.5/6/3 mm and the same JLC land (HDR-TH_20P-P2.54-V-M)")]),
    "MCP23S08-E/SO": dict(lcsc="C152205", role="U1: SPI I/O expander, opcode 0x40",
        basis="Microchip DS20001919F p.4, p.22, p.27-29 (1.8-5.5 V, 10 MHz at 2.7-5.5 V I-temp). The JLC listing says 4.5-5.5 V; the datasheet governs",
        alternates=[dict(lcsc="C631462", mpn="MCP23S08T-E/SO")]),
    "TMP122AIDBVR": dict(lcsc="C2877606", role="U2: temperature near the OLED (FW-UI-1 derate); CS# qualified by U10 (DECISIONS U20)",
        basis="TI SBOS272B p.2-3, p.9. Low stock at JLC: buy before the board run"),
    "TMAG5170A1QDGKR": dict(lcsc="C5220642", role="U8: 3-axis Hall sensor on the sensor tab (knob angle, push, removal)",
        basis="TI SBASAF4 p.4-6 (pins, ranges), p.16 (Hall location), p.28-29 (frames); exact active orderable per the owner's SOURCES.md (the DGKT is obsolete)"),
    "SN74LVC1G00DBVR": dict(lcsc="C7826", role="U9: BUS_BUSY = NAND(CS_EXP#, CS_OLED#)",
        basis="TI SCES212 pin functions p.3, switching p.6 (tpd 4.7 ns max at 3.3 V, 5.0 ns to 125 C)"),
    "SN74LVC2G32DCUR": dict(lcsc="C91874", role="U10: dual OR, CS_TMAG# and CS_TMP# = GPx OR BUS_BUSY",
        basis="TI SCES201N pins p.3, switching p.6 (tpd 3.8 ns max at 3.3 V, 4.8 ns to 125 C)"),
    "SRV05-4": dict(lcsc="C2836319", role="U4-U7: ESD arrays (J7 x2, buttons, sensor tab); same part as the controller's J7",
        basis="MSKSEMI SRV05-4; controller DECISIONS C26"),
    "GSD9605YB-5V2800": dict(lcsc="C530415", role="BZ1: self-oscillating electromagnetic buzzer, 2-12 V, -30..+85 C (replaces the 70 C part)",
        basis="LCSC C530415 listing (the spec sheet could not be fetched: access denied); DECISIONS U28",
        alternates=[dict(lcsc="C42420997", mpn="SMD-9650-3327", note="-20..+80 C, 3.3 V rated: fails the 80 C board case"),
                    dict(lcsc="C255327", mpn="GSD9605YB-3V2800", note="-20..+70 C: the replaced part")]),
    "AO3400A": dict(lcsc="C20917", role="Q1: buzzer low-side switch", basis="LCSC C20917 listing (30 V, 1.45 V max Vth, 48 mohm at 2.5 V)"),
    "1N4148WS": dict(lcsc="C2128", role="D1 buzzer flyback; D2 OLED RES# discharge", basis="LCSC C2128 listing (100 V, 150 mA, 4 ns)"),
    "0603WAF1000T5E": dict(lcsc="C22775", role="100 ohm 1 %: MISO source termination, buzzer gate", basis="UNI-ROYAL 0603 1 %"),
    "0603WAF3900T5E": dict(lcsc="C23151", role="390 ohm 1 %: TMAG5170 SDO series (limits a double select below 10 mA)", basis="UNI-ROYAL 0603 1 %"),
    "0603WAF1001T5E": dict(lcsc="C21190", role="1 kohm 1 %: button series", basis="UNI-ROYAL 0603 1 %"),
    "0603WAF1002T5E": dict(lcsc="C25804", role="10 kohm 1 %: pull-ups (buttons, GP3-GP5, GP7, CS#, ALERT, resets)", basis="UNI-ROYAL 0603 1 %"),
    "0603WAF1003T5E": dict(lcsc="C25803", role="100 kohm 1 %: buzzer gate pull-down", basis="UNI-ROYAL 0603 1 %"),
    "CC0603KRX7R9BB104": dict(lcsc="C14663", role="100 nF 50 V X7R: decoupling", basis="Yageo 0603 X7R"),
    "CL10A105KB8NNNC": dict(lcsc="C15849", role="1 uF 50 V X5R: OLED RES# timing", basis="Samsung 0603 X5R"),
    "CL10A106KP8NNNC": dict(lcsc="C19702", role="10 uF 10 V X5R: buzzer bulk", basis="Samsung 0603 X5R"),
    "CL21A226MAQNNNE": dict(lcsc="C45783", role="22 uF 25 V X5R 0805: J7 and OLED bulk", basis="Samsung 0805 X5R"),
    "Y31B13136FPLFG": dict(lcsc="C2798957", sourcing="jlc_global_sourcing",
        sourcing_note="JLC Global Sourcing (C2798957 is JLC's KSC223G LFG line, 0 in JLC stock): JLC buys from an authorised "
                      "distributor (Mouser / Newark, MOQ 1) during the order; $20 commodity-inspection fee per part kind, 9-20 business "
                      "days (terms as read 2026-10-18, jlc-max-r1 section 1)",
        distributor_read=dict(source="Octopart public search, evidence/jlc-max-r1/octopart-offers.json", read_utc="2026-11-26T04:41:09Z",
                              authorised_moq1_stock={"Mouser": 7910, "Newark": 4293}),
        role="SW1-SW3: START / STOP / BACK tact switches under the owner's metal caps",
        basis="UI-BOARD-REQUIREMENTS (KSC2 drawing figures as quoted); C&K catalogue KSC pages B-51..B-54 (LCSC copy, "
              "evidence/jlc-max-r1/reads/datasheets.json); JLC land = EasyEDA record KEY-SMD_4P-L6.2-W6.2-P4.00-LS10.0"),
}

OFF_BOARD = [
    dict(item="OLED module NHD-3.12-25664UCW2 (rev. 7)", source="enclosure controls BOM (Newhaven_OLED_module)", lcsc=None),
    dict(item="Jumper to controller J7: JST XHP-12 housing x2 + SXH-001T-P0.6 contacts x24, AWG28, 120 mm cut", source="enclosure harness_UI_fascia_to_controller", lcsc=None),
    dict(item="Sensor-tab harness: JST SHR-10V-S housing x2 + SSH-003T-P0.2 contacts x20, AWG28-30, about 150 mm, 1:1", source="enclosure BOM (to be added, R44)", lcsc=None),
    dict(item="Magnet dia 10 x 5 diametric Sm2Co17 (RECOMA 35E candidate), metal knob, owned caps, FKM diaphragms", source="enclosure controls BOM (R44)", lcsc=None),
    dict(item="Non-magnetic low-conductivity standoffs x3, 1.78 mm, M2.5, for the sensor tab", source="enclosure BOM (to be added, R44)", lcsc=None),
]


def query(code: str) -> dict:
    req = urllib.request.Request(API, data=json.dumps({"currentPage": 1, "pageSize": 5, "keyword": code,
                                                        "searchSource": "search"}).encode(),
                                 headers={"Content-Type": "application/json"})
    err = None
    for _ in range(3):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=40))
            for c in d["data"]["componentPageInfo"]["list"] or []:
                if c.get("componentCode") == code:
                    lib = {"base": "basic", "expand": "extended"}.get(c.get("componentLibraryType"), c.get("componentLibraryType"))
                    return {"jlc_library": lib, "jlc_stock": c.get("stockCount"),
                            "jlc_price_usd_qty1": (c.get("componentPrices") or [{}])[0].get("productPrice"),
                            "jlc_model": c.get("componentModelEn")}
            return {}
        except Exception as exc:        # noqa: BLE001 - retry then report
            err = exc
    raise SystemExit(f"JLC query failed for {code}: {err}")


def scan_read(code: str) -> dict:
    """Stock and library of one LCSC code from the jlc-max-r1 cached JLC reads (detail_<code>.json.gz, fetched 2026-11-26)."""
    import gzip
    f = UNIT / "evidence/jlc-max-r1/reads" / f"detail_{code}.json.gz"
    if not f.is_file():                     # parts chosen at layout: read 2026-11-28 into evidence/layout/stock-reads
        f = UNIT / "evidence/layout/stock-reads" / f"detail_{code}.json.gz"
    if not f.is_file():                     # J3 male header (owner 2026-11-28): layout/fetch_j3_candidates.py, prices dropped
        f = UNIT / "evidence/l1-fix/j3-search" / f"detail_{code}.json.gz"
    if not f.is_file():
        raise SystemExit(f"no cached JLC read for {code}")
    d = json.loads(gzip.decompress(f.read_bytes()))
    if "part" in d:
        d = {"data": d["part"], "fetched_utc": d["read_utc"]}
    c = d.get("data", d)
    c = c.get("componentPageInfo", {}).get("list", [c])[0] if "componentPageInfo" in c else c
    lib = {"base": "basic", "expand": "extended"}.get(c.get("componentLibraryType"), c.get("componentLibraryType"))
    fetched = d.get("fetched_utc") or d.get("_fetched_utc")
    return {"jlc_library": lib, "jlc_stock": c.get("stockCount"), "jlc_model": c.get("componentModelEn"),
            "jlc_assembly": c.get("assemblyMode"), "jlc_stock_checked": (fetched or "2026-11-26")[:10], "jlc_read_utc": fetched, "jlc_read": str(f.relative_to(UNIT))}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--from-scan", action="store_true",
                    help="offline: take stock / library from evidence/jlc-max-r1/ui-bom-scan.json and reads/detail_*.json.gz (2026-11-26 reads)")
    args = ap.parse_args()
    nl = attach_resolved(read_netlist(UNIT / "frozen/default.net"), UNIT / "frozen/resolved-components.json")
    path = UNIT / "bom/ui-parts.json"
    old = json.loads(path.read_text())["parts"] if path.exists() else {}
    today = datetime.date.today().isoformat()
    parts = {}
    for mpn, meta in PARTS.items():
        rec = dict(meta)
        if args.refresh and meta["lcsc"]:
            rec.update(query(meta["lcsc"]))
            rec["jlc_stock_checked"] = today
            alts = []
            for a in meta.get("alternates", []):
                a = dict(a)
                a.update({k: v for k, v in query(a["lcsc"]).items() if k in ("jlc_library", "jlc_stock")})
                alts.append(a)
            if alts:
                rec["alternates"] = alts
        elif mpn in old:
            for k in ("jlc_library", "jlc_stock", "jlc_price_usd_qty1", "jlc_model", "jlc_stock_checked", "jlc_assembly", "jlc_read_utc", "jlc_read",
                      ):
                if k in old[mpn]:
                    rec[k] = old[mpn][k]
            if "alternates" in old[mpn]:
                rec["alternates"] = old[mpn]["alternates"]
        if args.refresh and meta.get("listed"):
            q = query(meta["listed"])
            rec.update(listed_stock=q.get("jlc_stock"), listed_library=q.get("jlc_library"), listed_price_usd_qty1=q.get("jlc_price_usd_qty1"),
                       listed_stock_checked=today)
        if args.from_scan and meta["lcsc"]:
            rec.update(scan_read(meta["lcsc"]))
        parts[mpn] = rec
    by = defaultdict(list)
    for ref, mpn in nl.mpn.items():
        by[mpn].append(ref)
    for mpn, rec in parts.items():
        rec["designators"] = sorted(by.get(mpn, []), key=lambda r: (r.rstrip("0123456789"), int("".join(c for c in r if c.isdigit()) or 0)))
        fp = {nl.footprint[r] for r in by.get(mpn, [])}
        rec["footprint"] = sorted(fp)[0] if fp else ""
        rec["qty"] = len(rec["designators"])
    unknown = sorted(set(by) - set(parts))
    if unknown:
        raise SystemExit(f"netlist MPNs missing from PARTS: {unknown}")
    lines = [r for r in parts.values() if r["qty"]]
    basic = sum(1 for r in lines if r.get("jlc_library") == "basic")
    ext = sum(1 for r in lines if r.get("jlc_library") == "extended")
    out = {"schema": "temper.ui-board.parts.v1",
           "checked": "stock, JLC library type and price read from the public JLCPCB parts search "
                      f"({today if args.refresh else 'see jlc_stock_checked'}), read-only; datasheets are scratch copies outside the repo, "
                      "cited by document and page in each part's basis",
           "summary": {"bom_lines": len(lines), "lcsc_lines": sum(1 for r in lines if r["lcsc"]), "basic": basic, "extended": ext,
                       "no_lcsc": [m for m, r in parts.items() if not r["lcsc"]],
                       "global_sourcing": [m for m, r in parts.items() if r.get("sourcing") == "jlc_global_sourcing"], "placements": sum(r["qty"] for r in lines)},
           "parts": parts, "off_board": OFF_BOARD}
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=2, sort_keys=False) + "\n")
    with (UNIT / "bom/ui-parts.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Qty", "JLC Library", "JLC Stock", "Stock Checked", "Note"])
        for mpn, r in sorted(parts.items(), key=lambda kv: kv[1]["designators"][0] if kv[1]["designators"] else "~"):
            if not r["qty"]:
                continue
            w.writerow([mpn, ",".join(r["designators"]), r["footprint"], r["lcsc"] or "", r["qty"], r.get("jlc_library", ""),
                        r.get("jlc_stock", ""), r.get("jlc_stock_checked", ""), r.get("sourcing_note", "")])
    print(json.dumps(out["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
