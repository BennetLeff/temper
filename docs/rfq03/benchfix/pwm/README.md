# PWM source for Bench 1

**21 December 2026. Not yet run on a real Pico.** Tested by a host model of the timing hardware and by running the real
image in an RP2040 emulator.

A stock Raspberry Pi Pico makes the four PWM signals for the [command box](../box). The box decides whether they
pass; this only makes them. It has no part in safety: with it stuck in any state the box and the board must still stop.

## Wire it

| Pico | Box P7 |
|---|---|
| GP2 (pin 4) | 1 HA |
| GP3 (pin 5) | 2 LA |
| GP4 (pin 6) | 3 HB |
| GP5 (pin 7) | 4 LB |
| GND (pin 8) | 5 ground |
| **nothing** | 6 3.3 V. Leave open: the Pico runs from USB |

USB ties the computer's ground to Bench 1's logic ground. Use a laptop on battery or a USB isolator, and keep the leads under 15 cm.

## Make and load it

```
rustup target add thumbv6m-none-eabi
sh check.sh pwm.uf2
```

Hold BOOTSEL while plugging the Pico in, then copy `pwm.uf2` onto the drive that appears. **With the box unplugged from
P7**, put a scope on the four pins and go through the commands below before the first use.

## Use it

Any serial terminal that opens the port with DTR (`screen /dev/cu.usbmodem*` does). One command a line; every reply shows the state.

| Command | Does |
|---|---|
| `stop`, an empty line, or anything it does not understand | all four low |
| `run` | full bridge until stopped (or about 10 hours): HA with LB, LA with HB |
| `burst 20` | exactly that many cycles, then low |
| `f 60000` | frequency, also while running. Never above 100 kHz or below the floor |
| `f0 35000` | the resonance you measured. The floor becomes 1.15 × f0. Without it the floor is 60 kHz. `f0 none` forgets it |
| `dead 600` | dead time in ns, 500 to 2000 |
| `status` | shows the state |
| `stage2 on` | allows the next two. **Stage 2 only: they have no dead time** |
| `static HA` | one line high (also LA, HB, LB) |
| `nodead A` | HA and LA as exact complements (`nodead B` for the other leg) |

It powers up with everything low, 60 kHz and 600 ns. The green light means running. A command that starts something is refused while something runs: `stop` first.

It stops by itself when the terminal closes, USB resets, sleeps or is unplugged, or the program crashes.
**It does not stop if the computer freezes with the port open.** Use the box's STOP button.
**The frequency floor is only as good as the f0 you type.** Take the pan off and f0 changes: go back to `f0 none` first.

## Results

| Check | Result |
|---|---|
| Every frequency from 17.25 to 100 kHz in 83 Hz steps, six dead times, through a model of the timing hardware | only the two diagonals or all low; equal halves; dead time never short; ends low |
| 300,000 random commands | frequency and dead time never leave their limits |
| Real image in the emulator | low through start-up; exact bursts of 1 to 100; live frequency changes keep dead time; low 65 µs after `stop`; no left-over pulse after a stop; stops on port close and USB reset; no pulse while the port is not open |

Testing and review found four faults, all fixed: a 20 µs run of pulses when the port was not open, old pulses left queued after
a stop, an empty line ending in LF that did not stop, and a DMA stop that did not wait for its last transfer.

**Not covered:** real pin edges, real USB timing, the watchdog, and the delay of a DMA stop, which the emulator lacks.
At a live frequency change one half cycle may be longer than the other, once.
