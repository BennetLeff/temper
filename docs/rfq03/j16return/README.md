# J16 return and cable faults · U523–U525

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep the boards disconnected. No powered tests, manufacturing or ordering.** Stage15b supplies 15 V on J4.1. No remote J16 transmitter, keyed cable set or approved interface exists here.

## U523 · Separate the cable revisions

[The measured endpoints](../interface/endpoints.tsv) show that the existing R8-VIA controller routes J4.1 to R124.1. The [split trial](../j4split/merged.sha256) leaves J4.1 as a single plated no-connect and moves R124.1 to J16.1. J16.2 is on controller SELV ground alongside J4.2, J4.4 and J4.15. J4.3 carries 3.3 V and J4.9 carries PERMIT. The [legacy controller record](inputs.sha256) describes the 43025-1600 to 43025-1600 straight cable at line 116 and the older all-returns-open assumption at line 350.

| Combination | Where stage15b J4.1 can land |
|---|---|
| Legacy 16-wire J4 to original controller | 15 V at the logic input network |
| Legacy 16-wire J4 to split controller | 15 V on the isolated contact and pad |
| Revised J4 with cavity 1 empty at **both** ends | No cable path from that pin. The header itself still carries 15 V |
| Miscrimp in remote cavity 1 or breakout adapter | Controller ground, PERMIT, or the relocated R124 input, depending on the wire |

Keep old spares segregated. Require physical revision keying that excludes the legacy assembly. Keep contacts 2–16 straight by electrical number and exclude bridges or adapters from cavity 1 to either J16 wire. Reserve a separate keyed pair with verified polarity and the [inboard local exit](../j16fit/README.md). No far-end route follows from that fit study. Verify every cavity and isolation between unrelated conductors with loose cables. Inspect both vacant positions for terminals or stubs that end-to-end continuity could miss.

[The cable check](cables.tsv) rejects all 33 individual opens and 546 single-end swaps against the respective intended maps. The revised map includes an empty cavity and two abstract remote terminals. Swaps include cross-connector miswiring and moving the vacancy. Near means controller. Even with a floating remote pair, nine revised swap cases exchange grounds on a common net at the affected end. Board-level net checks can miss these. Passing the legacy wire map does **not** permit its use.

## U524 · Evaluate the return separately from feedback

[U475](../edgewire/link.cir) models a new sink referenced to the common return on a different proposed revision. Extending that common reference to J16.2 at the remote end adds a fourth parallel inter-board return. Compare a future **floating two-terminal output** across J16.1 and J16.2, with its control separated from both terminals and no remote ground bond. Keep the local disable circuit independent. J16.2 stays grounded at the controller in both models. This change isolates only the proposed output path. J4 still joins the boards’ grounds.

[All 16 open combinations](opens.tsv) assume J16.1 connected and a closed remote output. A 1 in the first column means open, in order J4.2, J4.4, J4.15 and J16.2. Ground means a path between board grounds. Sink means a path from the feedback wire to controller ground through the proposed output.

- Shared return masks a J16.2 open in seven of eight J4 return combinations. With all three J4 grounds open, J16.2 can become the sole modeled return for other loads. Reject reliance on that lead, trace and via for load or fault current.
- A floating output loses its loop if either pair wire opens. With both intact it can still close the loop when **all J4 grounds are open**. A valid-looking signal cannot establish main return continuity. Independently supervise the main reference and rail before any enable.
- A reversed shared pair can ground the feedback wire through J4 even with the switch open. An ideal floating bidirectional switch conceals reversal. Require polarity testing in either case.

The split receiver still has only R124 to GPIO35 with R123 and C97 to ground. There is no installed pull-up on that wire. U475's proposed two series 15 kΩ sections would change the nominal disconnected level to about 3.17 V at 3.3 V through R124 and R123. Reject level-only readers. Require fresh qualified frames and timeout to inhibit. The floating output requires new leakage, polarity, propagation, capacitance, partial-power, isolation and fault testing before using any U475 timing estimates.

## U525 · Check independent mating and withdrawal

[The graph](returns.rs) compares reachability to Boolean conditions across 64 contact subsets, two return designs, both pair polarities and both switch states. [The order sweep](orders.tsv) enumerates the 720 insertion orders of the four returns, J16.1 and J4.3. Each order includes every intermediate subset along its path. Reverse traversal covers withdrawal for this memoryless model. Counts overlap and are not probabilities.

| At least one intermediate state | Shared | Floating |
|---|---:|---:|
| J4.3 connected with J16.2 as only ground link | 72 | 0 |
| J4.3 connected without a modeled ground link | 144 | 180 |
| Asserted sink path possible before J4.3 connects | 336 | 240 |

With J16 mated first, a shared output bonds the grounds before J4 mates. With J4 mated first, its rail and other signals can connect without the feedback pair. Neither order establishes a permissive state. Carry the floating option forward only as a comparison. Require a de-energized service sequence and independent inhibit through partial connections and faults.

A graph edge represents a conductive path only. The model excludes other signal and protection paths, parasitics, alternate grounds, contact bounce, timing, currents, voltages and actual source availability. Even an asserted switch is hypothetical. Qualify backfeed, rail sequencing, wiring faults, single and combined opens, return shifts and full disable independently on a matched design.

Run `sh docs/rfq03/j16return/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) replays the original interface conflict and both baseline checks, applies the split schematic patch to a temporary copy, verifies the combined schematic hash and exports a fresh KiCad 10.0.4 netlist. Rust checks the selected endpoints, all three tables and six negative endpoint controls. [Hashes](results.sha256) bind the source evidence and replay. The separate split trial owns PCB verification.
