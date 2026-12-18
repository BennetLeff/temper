# Stop proof before Start and a second veto · U441–U443

**Keep J4 disconnected. Manufacturing and powered testing remain on hold.**
This disposable R8 host trial still admits a false release. The actual unbound
startup test refuses operation. Positive controls use the existing simulated
self-test and observe a 5% pan-detection request with the binding inhibited.

## U441 · Require a deliberate Stop cycle

The trial requires a seated knob and 15 trusted polls each of released,
pressed and released Stop before physical Start. Both primary GPIO reads
must agree. Each low needs its own GP1 flag and live low, sampled before
U422 combines the two. Reads after the Hall transfer give no extra credit.
The trial consumes permission at the final request check and clears it on
IDLE entry, a bad poll, a link gap, loss of seating or a Back veto.

The [replay](results.tsv) accepts 15 pressed polls and rejects 14. It accepts
a grant aged 999 ms and rejects 1,000 ms. A stuck-high input, an interrupt
flag alone and a low without the flag all prevent the request. One read
failure after the cycle blocks Start. A new cycle restores it. The cost is a
second deliberate button action, 45 qualifying polls and a short Start
window. The trial also rejects direct profile entry and clears the profile.
The poll counts and timeout are experimental choices.

## U442 · Reproduce the blind interval

A fault forcing GP1 high and its flag clear **during the release step**
admits Start even with Stop physically held in the model. A forged matching
low and flag can also satisfy the challenge without a press. After admission,
a healthy Stop withdraws the request in 10/10 phases. A held Stop hidden by
a new stuck-high fault withdraws 0/10. Each phase shifts onset by one
simulated millisecond relative to the 10 ms consumer. Observation ends 40 ms
after admission. These are modeled levels and register returns. No new
electrical or switch timing measurements were made.

## U443 · Treat Back as another Stop

A GP2 Back low on either primary read latches Stop. In the late GP1 fault,
a modeled Back press ten polls after Stop withdraws 10/10 requests at the
next consumer pass. An erroneous Back low also withdraws 10/10 without a
press. Both inputs share U1 and SPI. Hiding both misses 10/10. A false GP1
flag and a failed read each cause 10/10 precautionary stops in both builds.

The same register stream can mean released controls or a hidden demand.
This trial cannot distinguish those cases. Closing that gap requires
independent evidence of the Stop demand and verification of actual shutdown.
Do not promote this patch as a safety fix.

## Replay

From the integration worktree run
`sh docs/rfq03/stopproof/check.sh /Users/bennet/Desktop/temper`.
The runner verifies the native-21 stage15b identity
(`9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`),
the original inputs, UI U1 pad 11 GP1 and pad 12 GP2, and pinned trial
sources. It rebuilds U422 and the [trial](proof.patch) on temporary copies
with the U410 SPI hook and address and undefined-behavior sanitizers.
Both run transport regressions, startup and missing-blower controls, and
the [same fault schedules](bridge.c). The full transcript must match.
