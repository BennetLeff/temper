# Bench 1 audit fixes: shared brief

**Historical task brief. Several claims below were corrected by the work: see [README.md](README.md) for results.**

Target: the 290 x 190 mm Bench 1 induction power stage. PCB SHA-256 e1096a63..., from
`docs/rfq03/benchio/Temper-Bench1-IO-Study.zip`. Assembly packet: `docs/rfq03/benchparts/Temper-Bench1-Parts-HOLD.zip`.
Read first: `docs/rfq03/benchio/README.md`, `docs/rfq03/benchparts/README.md`, `docs/rfq03/benchsource/README.md`,
`docs/rfq03/benchsource/Supply.md`, `docs/rfq03/benchcam/Bench.md`. Skip `docs/rfq03/README.md` (very long history log).

## Audit findings being resolved (claims to check, not facts: refute any that are wrong)
- P1-1 U41/U42 VOUT+ (pins 28/29): nearest output capacitor C104/C108 about 26 mm away, nearest 100 nF about 29-33 mm.
  RECOM R24C2T25/R asks for >=2.2 uF + 100 nF close to VOUT+/VOUT-.
- P1-2 No precharge: closing K1/K2 near line crest rings the ~18.4 uF film bus to about 290-325 V. OVP trips near 280 V
  and drops both contactors. Modelled make current 140-177 A with an assumed 1 uH harness.
- P1-3 OCP, OVP, HOT5 UV and CT trips share U51.4 -> U58.4. A pin 4-5 (output-VCC) bridge on either hides those trips.
  Suggested test: short TP5 (ocp_node) to TP25 (ocp_kelvin_p), expect both DIS lines high.
- P1-4 PS1/PS2 share the J1 input and derate from 80 VAC, so a Variac on J1 cannot provide a low-voltage ramp.
  Suggested: open links J7-J8 and J9-J10 and feed isolated DC into J8(+)/J10(-).
- P2 R10/R12/R18/R20 3.9 ohm 1206 0.25 W: about 0.22-0.27 W at 661 nC, 60 kHz. U1/U2 have no DIS or INx filter capacitors.
  U26 C98/C99 about 14-15 mm away. A 3.3 V dip below 2.93 V clears the CT trip latch (U57 re-clocks U89).
  R24C2T25-R (18 V minimum, 3 kV) must never replace R24C2T25/R-R.
- Stop sequence: dropping PERMIT with >3.5 A in the tank latches U88/U89. Stop PWM, wait >=150 us, then drop PERMIT.
- Power: copper rise estimated 130 K still air / 70 K forced air at 28 A tank. Proposed 15 A Class CC time-delay fuse,
  1,440 W input cap. J1 UL group B/D ratings and fuse melting I2t were not confirmed.
- U71 stays fitted for any hazardous bus voltage. Q1 variant and small-reel TI buffers need 90 degree CPL changes.

## Rules
- Work only in this worktree, and write only in your own folder: `docs/rfq03/benchfix/<yours>/`. Scratch files go in
  `/private/tmp/claude-501/s/214509634375/scratchpad/agents/<yours>/`. Every other tracked file and ZIP is read-only.
- Do not commit, push, stash, buy, submit forms, upload files or contact anyone. Put no names, project names or emails in
  web requests. Do not touch other worktrees. Do not close or drive the KiCad app that is already open.
- Never mix in `pcb/temper.kicad_pcb`, root `elec/src/main.ato`, `s57` or stage15b. J4.1 stays disconnected from R8-VIA.
- No autorouter of any kind. Never weaken a design rule or add an exclusion to get a pass.
- Earlier audit scripts are in `/private/tmp/claude-501/s/214509634375/scratchpad/work/` (inrush.py, ring.py, sheet.py,
  therm.py, gap2.py, comp.txt = full pin-to-net list) and datasheets in `.../scratchpad/ds/`. Copy before editing. They
  are aids, not authority. Run Python on extracted files with `-I`. macOS has no `timeout`.
- Say "verified" only for what you ran or read this session, with the command or page. Mark assumptions and gaps plainly.
  A disproved finding or an honest "cannot settle on paper" is a good result; a papered-over one is not.

## Deliverable
`README.md` in your folder (short, plain, tables where useful), your scripts, and one `check.sh` that reruns your checks
from a clean checkout and exits non-zero on failure. Final message, under 400 words: result per finding, exact commands
run with exit status, files written, open gaps, anything that affects another folder.
