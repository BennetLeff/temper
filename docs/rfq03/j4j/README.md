# J4-J · Controller permit and J11 trial

**Schematic and host only. Keep the original boards disconnected.** Original stage15b J4.1 supplies 15 V to a controller logic position. No routed board, hardware qualification, target change or manufacturing release follows.

U37.4 moves to permit_raw. U57 now drives J4.9 and U9.2 together. U9.18 returns that downstream signal to GPIO36. U53 still feeds P03. U54 and U61 observe the same J16.1 wire. U55 clears U56 on loss of either observation or the interlock. U60 clocks U59 on RUN_EN withdrawal and the command is spent until U54 observes low. U58 checks RUN_EN, U54 and U59. U57 also requires U56 and U37. The four PWM signals remain unchanged.

[Settled search](veto.txt) starts reset and changes one input at a time. The 18 selected faults applied after a valid start expose U57 stuck high and reuse through U59 or U60. This is not exhaustive across fault onset times. In particular a U55 or U56 stuck high before a valid start can accept RUN before authorization. The K experiment separates these paths. The [DC screen](levels.txt) covers matched 3.0 V assumptions only. Actual rail tolerances, open circuits, partial power, common faults, setup, recovery, skew and propagation remain unqualified.

[Host replay](linked.txt) runs strict and [timestamped](../j4i/firmware/timestamp.md) modes. The latter observes the modeled grant at 625 µs and wakes 1 ms late. [Readback](readback.patch) rechecks interlock before release and grant plus interlock on return. Both fourth-transfer losses prevented pad release. Withdrawal inside the callback still issued one pad release before same-tick inhibition. The local power model blocked driver admission in these withdrawal tests. The model does not bound the duration or effect of a physical pulse.

From docs/rfq03 use a clean scratch directory and the [I build](../j4i/README.md). The controller rebuild requires the pinned Mac owner checkout, KiCad 10.0.4 and cached Atopile tooling.

```sh
set -eu
root=/Users/bennet/Desktop/temper
out=$(mktemp -d)
sh j4i/controller/check.sh "$root" "$out/controller" j4j
sh j4j/check.sh "$root" "${J4I_BUILD:?set to J4-I build}/sheet" "$out/controller"
```
