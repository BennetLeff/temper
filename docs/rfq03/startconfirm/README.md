# Checking buttons again after Hall · U360–U362

**The second read catches all three button changes that U348 missed during the Hall transaction. It still misses changes after its own snapshot.** Keep the experimental firmware INHIBITED, J4 disconnected and manufacturing on hold. The original root selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U360 · Veto a changed or untrusted press

The [patch](confirm.patch) applies after the [one-tick wait](../startwindow/README.md). On a demanded Hall pass, the UI task reads GPIO again after the sensor work and verifies direction and polarity. A second observed Stop latches immediately, before the configuration reads. Either snapshot can veto Start. The second one cannot supply another debounce count or advance the GPIO or Hall timestamp.

The [two-thread replay](adapt.sh) reuses the U348 reader and producer handoff. At tick 340 the Start reader arrives during Hall sampling at 113 µs. Changing the pins then to Stop, Back or released Start previously admitted one request in each case. All three now reject it. The Stop latch is checked before the second direction read and the Stop API sees the press on that same UI pass.

## U361 · Recheck bus errors and timing

The [fault fixture](audit.inc) independently fails each of the three reads and separately corrupts direction and polarity. All five cases reject Start and report Stop. The ordinary transport test also passes unchanged on the stock host configuration. The separate two-thread probe enables the binary semaphore wait used on target. Both tests use AddressSanitizer and UndefinedBehaviorSanitizer.

Three additional 24-bit transfers cost 30 µs per demanded Hall pass in the fake bus model. An unread eligible press over 86 ticks produces 37 confirmations, adding 111 transfers and 1,110 µs. The model excludes scheduler contention, target overhead and traffic from other tasks. The 100 µs expiry still starts at the Hall observation, so these transfers spend 30 µs of that interval before the reader can resume.

## U362 · Find the remaining timing window

The [sweep](results.tsv) uses 19 press times and ten control phases per offset. The modeled Hall observation occurs at 478 µs and publication at 508 µs. At a 1 µs wake delay, 113 and 479 µs readers each capture 190/190 Starts via the semaphore. At 577 µs the result is still 190/190 without a wait. At 578 and 999 µs, both lose all 190. All 950 separate Stop pulses register within ten ticks with no waits. At 113 µs, a 69 µs wake delay still captures all 190 and a 70 µs delay loses every Start. The longest successful modeled pause in this sweep is 464 µs.

**A later button change still defeats both snapshots.** The controls change the pins after the second GPIO read, during its direction check. Stop, Back and release each leave one admitted Start. The late Stop registers on the next poll. A lift after the Hall observation likewise remains unobserved at admission. Every result here concerns an API call. Physical protection, task deadlines and power transitions need separate evidence.

Run `sh docs/rfq03/startconfirm/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](cases.sh) applies the source changes and instrumentation only to disposable firmware copies.
