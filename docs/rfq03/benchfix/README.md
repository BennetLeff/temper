# Bench 1 audit fixes

**21 December 2026. HOLD: not cleared to order or power.** Paper, CAD and simulation only. The original Bench 1 board
(PCB `e1096a63...`) must not be built: L1 does not fit. The corrected candidate is PCB
`523c889b217e64c5969d6c678a1298a3dfc98f462c4508a49d6701ea63e4a503`.

| Folder | Result |
|---|---|
| [copper](copper/README.md) | Corrected board and package: L1 pin rows 25.0 to 19.5 mm, U41/U42 output capacitors at the pins, lead holes enlarged, 0.75 W gate resistors |
| [lands](lands/README.md) | Every footprint against its drawing. Open: RV1 lead forming, PS2 fifth position, PS2 pin tolerance |
| [sourcing](sourcing/README.md) | Parts, fuse and J1 ratings, BOM/CPL variant tool. `corrected/` there predates the moved capacitors; use the copper package |
| [margins](margins/README.md) | Thermal and stress limits. Written for the original board; the changed areas do not touch its hot spots |
| [precharge](precharge/README.md) | External 680 ohm precharge with bypass contactor. Not built |
| [bringup](bringup/README.md) | Staged procedure and trip tests for the corrected board. Not run |
| [box](box/README.md) | Command box and external fault latch: schematic, simulation and laid-out board. Not ordered or built |
| [pwm](pwm/README.md) | PWM source: Raspberry Pi Pico firmware, tested in an emulator. Not yet run on a Pico |

Limits: input 10 A RMS measured, tank 15 A RMS with about 1 m/s of air (19 A with 3-5 m/s).

Open before ordering: PS2 sample fit and pin tolerance (Mean Well says the fifth position is not a pin; keepout there unanswered, U937), traceable U71, JLC placement preview.
Open before power: precharge built and reviewed; command box and PWM source built and tested; qualified review of the mains
barriers, bonding and test voltages. A 3.3 V dip still clears U89, the latch that records
tank current seen after shutdown.

Each folder has a `check.sh`. [BRIEF.md](BRIEF.md) is the original task brief, kept for context.
