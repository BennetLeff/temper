# Temper · Bench 1 · supplier review packet

**Conditional-Go for DFM only.** This is the owner's packet. Do not upload the outer ZIP. No placement change, board purchase, production, connection or powered operation is approved. Treat each combination of files as one revision.

| Path in this packet | Use |
| --- | --- |
| fab/Quote.md | Price comparison, quote-form settings and supplier note. Keep automatic approval disabled. |
| fab/Bench1-Bare-HOLD.zip | Only Gerbers and drills. Use with fab/Fabrication.md for an authorized bare-board review. Check returns against J11.tsv, sections.tsv, Drills.csv and Inspection.csv. |
| JLC5/ | JLC5-BOM.csv and JLC5-CPL.csv are the paired **partial** Standard assembly inputs. JLC5-review.gtp is a matching paste proposal. The 425 placements exclude 36 required SMT parts and all eight terminals. No operation in this state. |
| benchdfm/ | Sourcing.md, the 11-line exception list External.csv, dated catalog, mapping and full 461-placement review pair. Five codes remain unassigned. Prevent automatic substitution. |
| fixture/ | One-page Fixture.svg, Fixture-BOM.csv, connector locator and full harness reference. Build F1 only with the two substitute loads. The full harness includes connections outside the test. |
| Temper-Bench1-Order-Review.zip | Complete parent record, including the original unassigned SMT export and the **full** stencil proposal. Do not mix that stencil with the partial assembly. |
| manifest.sha256 | SHA-256 digests of all other packet files. |

For any complete build retain the direct U88 trip, U89, R204 at 0 Ω and C208 absent. The U95 branch is test-only. Keep PS2 pending Mean Well confirmation. The RFQ 03 controller and stage15b remain disconnected. Neither the product enclosure nor the controller is part of this quotation.
