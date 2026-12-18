# Combined controller registration · U165

**Keep all 1,328 plated vias in the filled and capped process.** The combined J3 and RTD edit passes the nominal contact count checks. It also changes several small clearances on the back. Use the [combined inspection points](inspection.tsv) for this variant only.

The [replay](check.sh) takes the combined mask and paste artwork, drill and native board data and generates a new IPC-D-356 export from that layout. All [1,328 via identities](crosscheck.tsv) matched with at most 1.72 µm per axis. The six comparisons use the same [opening geometry and translation tests](../assembly/README.md) as U135. The [radial counts](radial.tsv) describe individual reachable contacts, not the result of one common shift.

| Measurement | U135 | Combined |
|---|---:|---:|
| Nominal front / back paste contacts | 181 / 4 | 181 / 4 |
| C42.2, C43.2 and C44.2 nominal overlap each | 54 µm | 15 µm |
| Back contacts that persist through every 25 µm translation | 4 | 1 |
| C45.2 to nearest separate drill | 64.364 µm | 93.615 µm |
| Nearest different-net back paste to drill, D4.2 | 310 µm | 360 µm |

The [first-contact changes](first.diff), [nearby openings](approaches.diff), [selected inspection changes](inspection.diff), [radial differences](radial.diff) and [common translations](shifts.diff) preserve which entries moved. The +60/+80 µm front translation adds 197 pairs and loses eight on both layouts. A 100 µm shift toward negative Y no longer adds the C45 back contact. A different diagonal translation can still reach it. No stencil registration, via cap flatness, solder joint or yield claim follows from this model. Run [extended.sh](../extended.sh) to rebuild from the pinned sources.
