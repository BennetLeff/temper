# Rear registration after U166–U168

The [final controller trial](../backvias/README.md) clears all four nominal backside drill contacts. **All 193 remaining contacts are on the front.** They include 181 paste contacts and 12 thermal vias between paste windows at U4.41. The [IPC check](crosscheck.tsv) independently matches all 1,328 vias. Keep the filled and capped process and review the [inspection points](inspection.tsv).

The [comparison](check.sh) requires the complete front set to match the combined parent. It reruns the native pad, X2 plot, drill and IPC checks and verifies 16 rear apertures. The U140 plot adapter names its temporary working directory j7. The [plot hashes](plots.tsv) and exported coordinates identify this distinct layout.

| Relative shift radius | Additional rear paste pairs possible | Additional rear mask pairs possible |
|---|---:|---:|
| 75 µm | 0 | 0 |
| 100 µm | 1 | 2 |
| 125 µm | 2 | 4 |
| 150 µm | 3 | 5 |

These [radial counts](radial.tsv) allow each pair its own direction. The [common translations](shifts.tsv) move all openings together. C45.2 is still 0.093615 mm from a ground drill, and C42.2 is 0.110 mm away. A clean nominal result does not establish registration capability. The [web checks](../webs/README.md) also use this trial's poses, mask and drill data. Replay through [extended.sh](../extended.sh).
