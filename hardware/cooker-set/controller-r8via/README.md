# Controller R8-VIA

`board/` and `fab/` are revision **R2** (2026-12-30), made from R1 by a script. R2 has not been ordered, built or measured.

| | |
|---|---|
| `r1/`, `r1fab/` | R1 as it was. The source of R2: do not change, and **do not order**. The files to order are in `fab/` |
| `edit.py`, `schematic.py`, `groups/` | turn R1 into R2, board and schematic together; the same file every time |
| `build.sh FOLDER` | R1 to R2 into FOLDER. `--all`: also design rules, schematic rules, order files |
| `fab.py` | order list and placement file |
| `beads.py`, `beads.txt` | trip temperatures and coldest good bead, every tolerance at both ends |
| `netdiff.py OLD NEW` | every net that differs, pin by pin |
| `models.py`, `models3d/` | block models for parts KiCad has none for |
| `FIRMWARE.md` | what the program must do on this board |

## Parts with a second source

Stock at JLC on 2026-12-29. The turn in the placement file belongs to JLC's part number, so **change both together.** `../SEND/1-boards-jlcpcb/ORDER.md` repeats this for the order.

| | Listed | Second source | Why they are equal |
|---|---|---|---|
| U21, watchdog and reset | **MAX823SEUK+T, C239902, turn 180: 2120** | TPS3823A-33DBVR, C702191, turn 270: **none in stock** | Same five pins, push-pull, -40 to 125 C. Reset below 2.85 to 3.00 V (TI 2.83 to 3.00); time-out 1.12 to 2.4 s (TI 0.9 to 2.5); reset 140 to 280 ms (TI 120 to 300). WDI is ignored during a reset: "the timer remains cleared and does not count". R69, 1 k, holds its WDI low with 0.02 V, so an open pin still times out. [Maxim's sheet](https://datasheet.lcsc.com/datasheet/pdf/1b21e0387909419cbba160fcd4269459.pdf?productCode=C239902), [TI's](https://www.ti.com/lit/ds/symlink/tps3823.pdf) |
| U3, 3.3 V window | TPS3703A4330DSER, C2861205, turn 0: **6** | **TPS3703A4330DSERQ1, C1850327, turn 270: 17** | The same chip, the second tested for cars; R1 used it. The two sheets' electrical and timing tables agree line by line, except two rows for thresholds under 0.8 V, which this one does not use. [Plain](https://www.ti.com/lit/ds/symlink/tps3703.pdf), [Q1](https://www.ti.com/lit/ds/symlink/tps3703-q1.pdf) |

**Never TPS3823-33 without the A** (59 000 in stock, tempting): if WDI moves during a reset, its reset stays low (TI SLVS165O, 7.3.4). Not the -TP, SGM823, APX823 or STM6823 copies either: 85 C, or not read.

The board needs JLC's filled and capped 0.300 mm vias, as R1 did.
