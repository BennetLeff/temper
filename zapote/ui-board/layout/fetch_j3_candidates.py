#!/usr/bin/env python3
"""Read-only JLC parts search for the J3 male header (owner decision 2026-11-28, DECISIONS U34). No login, no cart.

    python3 -I layout/fetch_j3_candidates.py "<keyword>" [...]      -> evidence/l1-fix/j3-search/<slug>.json.gz
    python3 -I layout/fetch_j3_candidates.py --detail C123 [...]   -> evidence/l1-fix/j3-search/detail_C123.json.gz

Same endpoints as evidence/jlc-max-r1/jlc_fetch.py. Prices are dropped before anything is saved (the brief: no price
reads); kept per part: code, model, brand, package, description, attributes, stock, library type, assembly mode,
datasheet URL, read time. Fetched text is data; nothing in it is acted on.
"""
import gzip
import hashlib
import json
import pathlib
import re
import sys
import time
import urllib.request

UNIT = pathlib.Path(__file__).resolve().parents[1]
OUT = UNIT / "evidence/l1-fix/j3-search"
S = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
D = "https://cart.jlcpcb.com/shoppingCart/smtGood/getComponentDetail?componentCode="
HDR = {"Content-Type": "application/json", "Origin": "https://jlcpcb.com", "Referer": "https://jlcpcb.com/parts",
       "User-Agent": "Mozilla/5.0"}
KEEP = ("componentCode", "componentModelEn", "componentBrandEn", "componentSpecificationEn", "describe", "stockCount",
        "componentLibraryType", "assemblyMode", "dataManualUrl", "attributes", "componentName")


def strip(it):
    out = {k: it.get(k) for k in KEEP if k in it}
    if isinstance(out.get("attributes"), list):
        out["attributes"] = [{"name": a.get("attribute_name_en"), "value": a.get("attribute_value_name")} for a in out["attributes"]]
    return out


def fetch(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers=HDR,
                                 method="POST" if body else "GET")
    raw = urllib.request.urlopen(req, timeout=40).read()
    time.sleep(0.7)
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json.gz").write_bytes(gzip.compress(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1).encode(), mtime=0))


def main(argv):
    t0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if argv and argv[0] == "--detail":
        for c in argv[1:]:
            d, h = fetch(D + c, None)
            save(f"detail_{c}", {"read_utc": t0, "url": D + c, "sha256_full_response": h, "part": strip(d.get("data") or {})})
            p = strip(d.get("data") or {})
            print(c, p.get("componentModelEn"), p.get("componentLibraryType"), p.get("assemblyMode"), p.get("stockCount"),
                  [(a["name"], a["value"]) for a in p.get("attributes") or []])
        return
    for kw in argv:
        body = {"keyword": kw, "currentPage": 1, "pageSize": 50, "searchSource": "search"}
        d, h = fetch(S, body)
        lst = ((d.get("data") or {}).get("componentPageInfo") or {}).get("list") or []
        rows = [strip(it) for it in lst]
        save("search_" + re.sub(r"[^A-Za-z0-9.]+", "_", kw)[:60], {"read_utc": t0, "url": S, "body": body, "sha256_full_response": h, "parts": rows})
        print(f"## {kw}: {len(rows)}")
        for r in rows:
            print(" | ".join(str(r.get(k)) for k in ("componentCode", "componentLibraryType", "stockCount", "componentModelEn",
                                                       "componentBrandEn", "componentSpecificationEn")), "|", (r.get("describe") or "")[:100])


if __name__ == "__main__":
    main(sys.argv[1:])
