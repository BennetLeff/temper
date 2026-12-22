# Precharge interface for `bringup` (revision 2)

Design on paper and in simulation. Nothing is built, wired or tested. It does not authorize power.

**Changed from revision 1: R1 is 680 Ω (was 330 Ω), no thermal cutoff, K3 has a 55 ms minimum, and a
two-pole lockable disconnect plus a 5 mA GFCI are required ahead of J1.**

## Supply chain

```
wall - GFCI cord set (5 mA, manual reset) - lockable 2-pole disconnect - J1        (K4 neutral: disconnect load side)
J14 - K1 - K2 - [ R1 680 ohm  ||  K3 ] - J13
```

Required external parts: GFCI cord set (Leviton GSCM1-3C) and lockable 2-pole disconnect (Eaton DG221URB),
neutral terminal block after it. Parts and wiring are in [README.md](README.md).

K1/K2 open only one conductor. **The disconnect, locked open, is the only thing here that opens both.**
F1 is KLDR015.TXP (15 A); running input is limited to 10 A RMS.

## Values to copy

| Item | Value |
|---|---|
| R1 resistance, K3 released, unpowered | **646 to 714 Ω** |
| K2 aux (13-14) closing to K3 aux (13-14) closing | **55 ms minimum**, 150 ms maximum; expected 68 to 101 ms |
| Earliest PERMIT / PWM after mirror B opens | **0.5 s**, and only with lamp H1 lit |
| Lowest line voltage at which K3 is sure to close | 106 V RMS |
| Bus peak during a start, limit | 1.41 x line RMS + 35 V; any BUS_FAULT fails |
| Peak line current at K3 make (spike, microseconds), limit | 60 A |
| FIELD_24 current with K1, K2, K3 and H1 on | about **0.35 A**, at most 0.44 A |
| FIELD_24 supply rating | at least **24 W, 1 A**, floating output |

## Start sequence

Times are from the moment the **second** of K1/K2 makes (its mirror opens just before).

| Time | Event | What can be observed |
|---|---|---|
| 0 | K1 and K2 closed, bus charges through R1, about 0.27 A peak | J11.9/.10 "not open" |
| < 10 ms | bus passes about 29 V | J11.11 (bus present) high |
| 3 to 12 ms (assumed) | K4 operates | only if J13 to neutral reaches 96 V |
| 68 to 101 ms | K3 closes (K4 plus 65 to 89 ms) | lamp H1 lights |
| >= 500 ms | earliest PERMIT / PWM | H1 lit and bus as below |

Do not start PWM unless H1 is lit. The board does not check this.

## Bus voltage, no load

| Line, V RMS | Lowest bus when K3 makes at 55 ms | Same at 72 ms or later | Bus 0.5 s after start | Highest peak, 55 ms | Highest peak, 72 ms or later |
|---:|---:|---:|---:|---:|---:|
| 108 | 111 V | 119 V | about 151 V | 178 V | 173 V |
| 120 | 124 V | 133 V | about 168 V | 198 V | 192 V |
| 132 | 137 V | 146 V | about 185 V | 218 V | 212 V |

OVP trips at 273.5 to 286.5 V. Without the resistor the same closing can reach 322 V.

## Stop and restart

K1/K2 open 20 to 30 ms after coil removal. K3 follows, about 40 to 60 ms after the command (assumed).
**Mirror A now means "K1 open and K3 open"**; allow 100 ms for J11.9 (the
`benchproof/sequencer.md` host model allows 50 ms: raise it before using that sequencer with K3). The unloaded bus decays with a 4.7 s
time constant; wait for your discharge check. No extra delay is needed for the resistor. For service, open
and lock the two-pole disconnect, then verify the bus is discharged.

## Limits for bring-up work

- Below 106 V line (a Variac on J1) K3 may never close. The bus then charges through 680 Ω and **must not be
  loaded**.
- With isolated DC fed into J8/J10 (links J7-J8, J9-J10 open) R1 is not in the DC path. If J1 is also powered
  and K1/K2 are closed, K3 closes normally.
- J11.9 "not open" with everything off means K3 or K1 is welded or a wire is off. Do not start.
- A line dropout with PWM running can still trip OVP if the line returns within about 40 ms (K3 still closed)
  after the load has emptied the bus. That trip stops safely.
- A GFCI trip under PWM is possible from high-frequency earth leakage (not analysed). Do not defeat the GFCI.

## Unpowered checks, every session (disconnect locked open, bus verified discharged)

| Check | Pass |
|---|---|
| Resistance K3 1/L1 to 2/T1, K3 released | 646 to 714 Ω |
| J14.1 to J13.1, K1 and K2 released | open (> 10 MΩ) |
| Disconnect open: both poles, supply side to J1 side | open |
| K4 contact 11 to 14, unpowered | open |
| Mirror chain, K1 21 to the J12.3 wire, K1 and K3 released | closed (< 2 Ω) |
| Same, K3 armature pushed in by hand at its front test point | open |
| R1 terminals to its case, 500 V DC insulation tester | > 100 MΩ |
| R1 case and plate to protective earth | < 0.1 Ω |

## Powered checks, only under a separately authorized test plan

| Check | Pass | Fail |
|---|---|---|
| GFCI test button before each session | trips, resets by hand | does not trip |
| J13 wire lifted from board and insulated: K2 aux to K3 aux time, 20 starts | 55 to 150 ms | earlier, later or never |
| Bus peak, 20 starts at random phase | <= 1.41 x line RMS + 35 V | higher, or any BUS_FAULT |
| Bus 0.5 s after start | 1.41 x line RMS, -5 / +2 V | outside |
| Peak line current, probe of at least 1 MHz | <= 60 A | higher |
| K3 coil wire removed, K1/K2 closed 10 min, no load | H1 off, R1 cold, bus charged | heating or smoke |
| J13 wire lifted and tied to neutral through 100 Ω 10 W, K1/K2 closed 10 s | H1 stays off | H1 lights |

The last row puts about 16 W into R1 and 2.4 W into the test resistor at 120 V; both terminals are at mains.
