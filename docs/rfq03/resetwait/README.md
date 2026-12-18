# Reset request timing at the receiver · U487–U489

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This host comparison concerns R8-VIA `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` and the separate [U474 circuit candidate](../resetproof/README.md). Keep J4 disconnected and manufacture on hold. The target remains INHIBITED. All requests use the test binding with simulated inputs. No hardware interface is opened.

## U487 · Capture the real request routine on a fake bus

The [host fixture](host.c) runs the original binding, [U51](../protection/reset.patch) and U51 plus the [wait trial](wait.patch) in separate sanitized binaries. The [build](build.sh) extracts the actual status, delay and reset callback bodies from the pinned hardware adapter. Fake transports return a cached expander word, record the GPIO writes and advance simulated time. The host uses the existing BENCH fixture for positive controls only. One case initializes the INHIBITED binding and must never issue a pulse.

The [host trace](host.tsv) lists case, wait calls, status polls, GPIO writes, falling edge and rising edge in µs from the first observation. Zero writes means no pulse. The original sent immediately. U51 sent at 1,000 µs with an exact artificial delay. Both kept the line low for 20 µs. Neither met the revised receiver’s healthy startup timing for the modeled clock pair.

## U488 · Leave room for both counters

With the pinned 1 kHz configuration, the extracted adapter rounds up to whole milliseconds and adds a tick. The model resumes at the selected tick boundary, without scheduling overhead. Each trial sweeps all 1,000 integer microsecond offsets from the preceding tick. For the nominal cases the acquisition loop runs every 625 µs during this wait.

| Requested wait | Adapter ticks | Modeled wait | Phases earlier than 1,036 µs |
|---|---:|---:|---:|
| U51, 1,000 µs | 2 | 1,001–2,000 µs | 35 of 1,000 |
| Trial, 1,100 µs | 3 | 2,001–3,000 µs | 0 of 1,000 |

The [waveform adapter](handoff.rs) uses the actual recorded edges in [21 simulations](gate.tsv). It sets the two independent periods to 1,010 ns and retains U474’s relative phase. Health starts at the first observation, 10 µs after simulation origin. Both GPIO transitions receive the same illustrative 200 ns propagation delay. The circuit denied a request at 1,035 µs and accepted one at 1,036 µs. Only that phase and model establish this boundary. The 1,000-phase counts compare host timestamps to the boundary. They are neither observed field rates nor 1,000 circuit simulations.

The 1,100 µs choice exceeds the simple 1,026-period bound of 1,036.26 µs at this example period. Exact-delay and both scheduler endpoints accepted the healthy request. With acquisition paused the 2,001 µs wait exceeded the 2,000 µs sample-age limit. The candidate refused without retry. No sample-age or confirmation requirement was relaxed.

## U489 · Separate transmission from acceptance

The software callback returned success in five cases where Q remained low. These were the hidden 400–600 µs fault, a 40 ns fault after the final read, a 100 ns fault during the pulse, and separate losses of power validity and clock validity. The first fault occurs in both the host and circuit. The other four are downstream waveform injections. A final observed fault, stale ADC, 1,099 µs short wait, initial fault, missing confirmation, inhibition and premature repeat each produced no GPIO writes. No case asserted simulated PERMIT. A longer delay cannot prove uninterrupted health, correct power behavior or valid supervision. Preserve independent fault shutdown and qualify actual clocks, pulses and timing. Never automatically retry a rejected request.

From the integration checkout run `sh docs/rfq03/resetwait/check.sh /Users/bennet/Desktop/temper` with the original worktrees, C11 sanitizers, Rust and ngspice with XSPICE. The replay verifies hashes and reconstructed inputs, checks both transcripts and rejects an edge moved one microsecond early and a missing accepted pulse.
