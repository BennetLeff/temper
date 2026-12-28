# Water and cracked-glass detector: a study, not part of the cooker

2026-12-27. **Left out of the first cooker. Do not build from this.** Nothing was built or wetted, and version 3 has not been reviewed.

- `REPORT-v3.md`: the last version; it builds on parts of `REPORT-v2.md`. `netlist.csv` and `parts.csv` belong to version 3.
- Version 1 (not kept here) was dangerous: it cut the heat within 15 ms, and so took away the very current a GFCI trips on. The cooker would have stayed live.
- Why it was left out: about 55 lines of parts, most without a price, and a relay at 54 to 76 °C where its maker allows 60.
- What holds instead: a GFCI at the wall, somebody watching, unplug if water gets in (`../../OPEN.md` R14).
- Scripts the reports name (`v3/net.py`, `place.py`, `pods.py`) are not in the repository; they were working files.
