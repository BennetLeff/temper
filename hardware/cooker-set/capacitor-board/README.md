# Capacitor board

Fifteen 100 nF capacitors (B32643H8104J000, 1.5 uF together) in the lead between the power board's J2 and the coil. Why: `../tank/README.md`.
112 x 108 mm, two layers, 2 oz copper. **Drawn and rule-checked, not built.** `make.py` draws it; `../boards.sh` rebuilds and checks it.

- J1 goes to the power board's J2, J2 to the coil's outer lead. Both are the same M4 terminal as on the power board. The two may be swapped without harm.
- The whole board is at tank voltage: up to 393 V rms, about 850 V peak to earth. Between its two terminals only about 75 V rms at 24 A.
- Nylon screws and standoffs, 10 mm or more off the base. Keep it as far from low-voltage parts as the enclosure layout says.
- R1 and R2 (220 k each) drain it to under 5 V in about 3 s after a stop.
- No spare places: with a coil that reads low (81 uH), 18 parts gave no more power than 15 (`../tank/loop_check.txt`).
