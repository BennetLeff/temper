# Switched end resistance and late withdrawal · U671–U673

**The two open low paths no longer suffice to imitate authorization in this model. A common command that reproduces all three paths still passes.** A withdrawal 0.5 µs before the decision can still be missed. These tests require a hypothetical new remote source, new return sensing and a different protocol. Keep J4 disconnected and powered testing and manufacturing on hold.

Run `sh docs/rfq03/gatecheck/review.sh` from the repository root for all eleven offline groups since U633. Use `sh docs/rfq03/gatecheck/check.sh` for this group alone. See the [runner](run.sh), [pinned inputs](results.sha256) and [transcript](results.txt). The temporary [trace change](gated.patch) and [load change](bounds.patch) apply to copies of the U662–U668 host model. They do not modify either board or firmware. The combined run needs C11 with address and undefined behavior sanitizers, libm, Python 3.9+, Node 18+, shasum, patch and standard shell tools.

## U671 · Require evidence that the end branch can turn both on and off

Start with the [two low branches](../returncheck/README.md) and [normally open third contact](../gatedframe/README.md) in series with the remote 330 kΩ resistor. All paths share a single 49.9 Ω return. A refusal commands both 3.90 kΩ paths closed and leaves the end branch open. A release opens both low branches and closes the end branch. In the third HIGH only, open that end branch again from nominal offsets 1,812 to 1,835 µs relative to the first release. This 23 µs interruption tests for a stuck end contact. It does not authenticate the command source.

Retain the U662 simultaneous wire and shunt assumptions. With ±1% resistors, 0–50 Ω closed contacts, at least 10 MΩ per fully open branch, W between 76% of the rail and rail + 50 mV, 0–100 mV offset and ±100 µV total shunt error, [the bounds](proof.cjs) are as follows.

| Physical state | Shunt reading, µV | Screen |
|---|---:|---|
| Both low paths open, end enabled | 223.018–699.769 | 190–1,000 |
| All three paths open | −100 to 155.186 | −100 to 170 |
| One low path closed, W reading ≥60% | ≥19,956.855 | Deny HIGH |
| Normal LOW | Retain U665 lower bound | ≥2,000 |

A high wire reading remains mandatory during the interruption. The earlier 150 µV cutoff admits 154.640 µV with three 10 MΩ paths and maximum positive error. The new 190 µV cutoff separates these extremes. Three 5 MΩ paths at W = 3.2 V can still reach 195.805 µV. Intermediate values, missing observations and incoherent pairs deny the trial. These bands are conditional on input loading, leakage, simultaneous measurements, error, bandwidth and settling. They give no installed component guarantee.

## U672 · Retain a 2 ms observation window

Keep the checks at 320, 520, 900 and 1,300 µs. Start the final 10 µs observations at 1,790 µs and finish at 1,990. The [receiver](window.cjs) requires **one uninterrupted run of one to three OFF readings** strictly between two enabled endpoints. LOW observations are still at 520 and 1,300. These 25 pairs supplement the [timing checks](../risecheck/README.md).

Allow launch plus flight of 0–130 µs, phase scaling 0.99–1.01, ±1 µs switching displacement and ±1 µs observation displacement. The first final observation is at least 183.40 µs after opening the low branches. It precedes the earliest interruption by at least 1.88 µs. The final observation follows restoration by at least 4.65 µs. The visible duration ranges from 18.77 to 27.23 µs, allowing one to three 10 µs ticks. This assumes a valid reading on one side or the other of a transition. An aperture straddling a transition could still return an invalid reading.

The checker accepts exactly 54 of 2,097,152 final binary masks. A separate 105,381-case timing sweep passes all schedules. The 230,400 load pairs use the strongest HIGH load before the interruption and no end path for the weakest LOW pull-down. The slowest 76% rise and 24% fall take 179.764826 and 51.708180 µs. W reaches at least 79.391% by 183 µs. The whole-frame analysis in U669–U670 uses the unmodulated variant. The two-load trace replay below tests the interruption through 2 ms only. The [U676 extension](../gapframe/README.md) bounds the following fall and next rise with the interruption included.

| Two-load replay at 3 V | Voltage spacing accepted | Return accepted |
|---|---:|---:|
| Healthy | 202/202 | 2/2 |
| Retimed forcing, one failed contact | 202/202 | 0/2 |
| Both low paths broken, end command independent | 202/202 | 0/2 |
| Shared erroneous release of the two low paths alone | 202/202 | 0/2 |
| End contact stuck on, with or without both low paths broken | 202/202 each | 0/2 each |
| All three paths obey the same erroneous command | 202/202 | 2/2 |
| Withdrawal at 1,999.5 µs | 202/202 | 2/2 |

The voltage column tests 101 input thresholds at each load. The return column tests one trace per load. The nominal launch plus flight is 130 µs, so the actual gap in those traces is 1,942–1,965 µs. The two common-command names distinguish an independent end authorization from one corrupted command to all three paths. A command shared by all three reproduces the healthy voltages and readings exactly. The replay also rejects 356 malformed, missing or inconsistent controls.

## U673 · Bound exposure from an old sample

At 1,989.5 µs a persistent withdrawal is seen at 1,990 in both nominal traces. At 1,999.5 µs it is missed even though the ideal shunt has already left the band by 2,000. A simultaneous recheck could catch the latter only if the total delay from loss to veto is at most 0.5 µs, giving withdrawal priority on a tie.

The [delay comparison](proof.cjs) sweeps 381 loss instants at 50 ns resolution from 1,990 through 2,009 µs. Compare the last planned observation, an additional recheck at 2,000 and a continuous veto. Assume persistent loss, fixed latency and automatic expiry at 2,010 µs to count only exposure inside this one window. With zero latency the recheck blocks all 201 losses at or before authorization. With 1 µs latency it misses 20. A sampled decision can then remain active for the entire 10 µs window. An ideal continuous veto with that same latency limits the modeled overlap to 1 µs. No such veto or measured latency is available. The example expiry is an analysis boundary and gives no guarantee about running behavior.

Retain independent source authorization, independent withdrawal and measured timing as open requirements. These results do not authorize the circuit, identify compatible hardware or remove the stage15b J4.1 conflict.
