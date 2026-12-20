"""Extend the original name-based KiCad rules for the three electrical domains."""

import re
from pathlib import Path

assert Path(".scratch").exists() and __debug__
dru = Path("section.kicad_dru")
original = dru.read_text()
base, tail = original.split('(rule "SELV', 1)
lv, pe = tail.split('(rule "PE', 1)
low = set(re.findall("A.NetName == '([^']+)'", lv))
hot = set(re.findall("B.NetName == '([^']+)'", lv))
assert (len(low), len(hot)) == (57, 136)
field = set(
    "fet_bias_a fet_bias_b fet_g_a fet_g_b field_24 field_k field_led field_ref field_ret mirror_led_a mirror_led_b nc_a nc_b sink_a sink_b".split()
)
observer = set("obs_div_a obs_div_b obs_div_c obs_in obs_hvin obs_hldo".split())
mains = {"bridge_feed", "series_mid"}
pins = {s.split()[1] for s in Path("pins.tsv").read_text().splitlines()}
added = pins - hot - low - field - mains - observer - {"pe"}
assert added == set(Path(__file__).with_name("logic.txt").read_text().split())


def expr(prefix, names):
    return "(" + " || ".join(f"{prefix}.NetName == '{n}'" for n in sorted(names)) + ")"


def include(text, prefix, n, group):
    key = f"{prefix}.NetName == '{n}'"
    assert text.count(key) == 1
    return text.replace(key, key + " || " + expr(prefix, group))


lv = include(include(lv, "A", "permit", added | field), "B", "bus_p", observer | mains)
pe = include(pe, "B", "bus_p", observer | mains)
s = base + '(rule "SELV' + lv + '(rule "PE' + pe
for title, left, right, gap in [
    ("Contactor return to unswitched HOT", mains, hot | observer, "3.2"),
    ("Observer to unrelated HOT", observer, hot - {"hv_ret"}, "3.2"),
    ("Field to controller separation", field, low | added, "4.0"),
]:
    s += f'\n(rule "{title}"\n  (condition "{expr("A", left)} && {expr("B", right)}")\n  (constraint clearance (min {gap}mm)))\n'
dru.write_text(s)
groups = {
    "hot": hot | observer | mains,
    "field": field,
    "logic": low | added,
    "pe": {"pe"},
}
Path("domains").write_text(
    "".join(f"{n} {tag}\n" for tag, ns in groups.items() for n in sorted(ns))
)
