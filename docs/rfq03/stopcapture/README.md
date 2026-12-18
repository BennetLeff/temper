# Polling the Stop interrupt flag · U420–U422

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The experiment uses the pinned RFQ 03 UI and isolated R8 host code. Keep J4 disconnected and manufacturing on hold.

**A pending flag can preserve a Stop pulse between polls.** The host trial also exposes a smaller interval where a GPIO read erases a pulse before the application observes it. Neither path can detect a physical input that remains high. The added reads consume 20 µs of the simulated Start handoff budget.

## U420 · Use the existing SPI path

The [board check](check.sh) resolves U1 as MCP23S08-E/SO with GP1 on pad 11 connected to GP1_BTN_STOP. Its interrupt output, pad 8, has the sole occurrence of net `int` in the pinned UI layout. There is no interrupt wire to the controller. The [host patch](capture.patch) instead compares only GP1 with its released high level. It sets DEFVAL and INTCON before GPINTEN, checks configuration at setup and on each poll, then reads INTF before **every** GPIO read under the same bus lock. That includes both post-Hall reads. An indicated interrupt vetoes Start and requests Stop before the GPIO read. Captured port bits never grant Start.

Register behavior follows Microchip's [MCP23008/MCP23S08 data sheet DS20001919F](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/MCP23008-MCP23S08-Data-Sheet-20001919F.pdf), SOIC pin diagram p. 3, registers 1-3 through 1-5, registers 1-8 and 1-9 on pp. 16–17 and §§1.7–1.7.1 on p. 20. INTF reports the interrupt source. INTCAP retains the first captured port value. Reading INTCAP or GPIO acknowledges the interrupt once its condition has gone away. The proposed order uses INTF to avoid treating a previously captured low as a new press.

## U421 · Sweep pulse phase

The [driver](bridge.c) reuses U410's two-read SPI transport and return hook. It models a single GP1 falling edge and an ideal pending flag retained until an acknowledging read with the pin high. The synthetic input acts directly at the expander pin. Each width is tested at all 1,000 integer microsecond onset offsets within a 1 ms poll, cycling through ten consumer phases. Every withdrawal is checked against an independent interval calculation and must reach the simulated 10 ms consumer by the first eligible tick or the next after a late poll.

| Low width | U410 withdrawals | With flag | Flag alone | Cleared unseen with flag |
|---|---:|---:|---:|---:|
| 4 µs | 8 | 988 | 980 | 12 |
| 12 µs | 24 | 1,000 | 976 | 0 |
| 1,000 µs | 1,000 | 1,000 | 0 | 0 |

U410 samples GPIO at 7 and 37 µs. In this trial the flag and GPIO completion pairs occur at 37/47 and 77/87 µs. A 4 µs pulse starting at 38–43 or 78–83 µs starts after the flag sample and has ended by the GPIO read. That read clears the event. The 12 µs result depends on the modeled 10 µs interval. The model omits propagation, filtering, timing within a transfer, concurrent changes, electrical noise, task stalls and actual switch dynamics. These counts give no physical detection guarantee or occurrence probability.

## U422 · Test fault coverage and timing cost

Across ten consumer phases, with a 1 ms press and both GPIO replies falsely high, withdrawal rises from 0/10 to 10/10 if the flag path remains valid. A false clear on INTF as well, or a stuck-high pin, gives 0/10. With no press, a failed flag read, a spurious flag or disabled GPINTEN causes 10/10 withdrawals for each case. A low on GP4 or an old low in INTCAP causes zero. These exercises add 360 schedules across two builds to the 6,000 pulse cases.

An additional 61 delays per build challenge the last post-Hall read. Hall acquisition and publication move from 488/528 to 538/598 µs in the acceptance tick. The first added delay that rejects Start falls from 60 to 40 µs under the unchanged 100 µs expiry. Measure transaction and scheduling latency before evaluating this tradeoff on hardware.

From the integration checkout run `sh docs/rfq03/stopcapture/check.sh /Users/bennet/Desktop/temper`. Two fresh host builds run under AddressSanitizer and UndefinedBehaviorSanitizer. The [transcript](results.tsv) also includes both transport suites. Positive Start uses a simulated successful self-test. The real unbound startup and the missing-blower control issue no request. The power service stays inhibited. No image or device was changed.
