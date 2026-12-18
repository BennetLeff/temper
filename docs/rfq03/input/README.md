# R8 input reads during a poll · U229–U231

**A control read can accept a waiting Start after the UI task has observed Back.** The isolated U231 trial closes this window in the host model. The test exercises button APIs on the combined U47 INHIBITED diagnostic. It does not exercise state transitions, power requests or a device.

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold. No original firmware, RFQ file or device changed.

## U229 · Read between the GPIO and configuration results

The control task runs on core 1. The UI I/O task runs on core 0. The [existing test](../firmware-audit/README.md) observes controls at scheduler boundaries. The [new test](overlap.c) calls the button API from the mocked SPI driver while the UI task is outside its critical section. The bus mutex stays held. This forces one legal order of calls without relying on thread timing.

With the knob seated, hold Start from tick 320 until its low level has debounced. Leave that press unconsumed. At one of five consecutive ticks, challenge the next expander poll and read Start during the direction or polarity transaction. The GPIO read has already completed or failed. The second transaction also follows the direction result. The consumer may still see the previous snapshot. For the polarity challenge, invert the Stop input while pressing Stop so the GPIO byte alone looks released.

| [Start accepted](results.txt) | Original R8 | U152 | U231 |
|---|---:|---:|---:|
| Back sampled low | 10/10 | 10/10 | 0/10 |
| GPIO read failed | 10/10 | 10/10 | 0/10 |
| Wrong direction register | 10/10 | 10/10 | 0/10 |
| Polarity hides Stop | 10/10 | 10/10 | 0/10 |
| Stop sampled low | 0/10 | 0/10 | 0/10 |

Each low Stop was available immediately. All inverted Stop cases reported Stop after checking polarity and reconfiguring. In a separate test a previously confirmed Back still read true during a failed GPIO poll on R8 and U152 in all ten cases. After the poll it remained true on R8 alone. U231 suppressed both observations.

## U230 · Find the end of the window

Delaying the consumer until after publication blocked all 20 challenged Starts on every version. A separate test invokes the same consumer at the first Hall transfer after Back goes low. At this point both expander configuration reads have succeeded. R8 and U152 each admitted 10 of 10 Starts. U231 admitted zero. Guarding only the configuration reads would leave this later interval exposed.

The counts cover selected interleavings. They give no probability or measured duration. A held Start did not trigger another acceptance. After a confirmed release, a new press still worked.

## U231 · Publish before admitting a request

Apply [the U152 patch](../firmware-audit/back.patch) first, then [sample.patch](sample.patch) on the private copy. The UI task sets a flag under its existing critical section mechanism before reading GPIO, then clears it in the critical section that publishes the completed snapshot. Start, Back and temperature steps return false while sampling. Stop remains available throughout. The flag adds no lock around SPI.

In ten clean Start and ten clean knob cases, each deferred request succeeded once at the immediate retry. The prior [age and recovery tests](../firmware-audit/back.c) reproduced U152 output exactly. A legitimate input could still be delayed or missed if repeated control reads coincide with sampling. The change cannot recall an already accepted request or detect a pulse entirely between polls. Review real scheduling, task stalls and response time before considering adoption.

Run `sh docs/rfq03/input/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) rebuilds the [parent](parent.sha256) and integrated source in temporary storage. It verifies [host inputs](src.sha256) and [result hashes](results.sha256), then runs 110 cases per version and transport regressions under AddressSanitizer and UndefinedBehaviorSanitizer. It builds no target image and installs nothing.
