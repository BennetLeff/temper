"""Rebuild the net -> domain table that unified/spacing.rs reads, from the name lists in the
project .kicad_dru (the same three groups unified/rules.py wrote). argv: section.kicad_dru out"""

import re
import sys
from pathlib import Path

rules = re.split(r"\n(?=\(rule )", Path(sys.argv[1]).read_text())


def names(title, side):
    (rule,) = [r for r in rules if r.startswith('(rule "' + title)]
    return set(re.findall(side + r"\.NetName == '([^']+)'", rule))


field = names("Field to controller separation", "A")
hot = names("SELV to HOT", "B")
logic = names("SELV to HOT", "A") - field
assert not (field & hot) and not (logic & hot) and field and hot and logic
groups = {"hot": hot, "field": field, "logic": logic, "pe": {"pe"}}
Path(sys.argv[2]).write_text("".join(f"{n} {g}\n" for g, ns in groups.items() for n in sorted(ns)))
