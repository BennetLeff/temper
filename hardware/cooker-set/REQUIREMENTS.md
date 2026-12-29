# Requirements: fixed

**Hard requirements since 2026-12-23. Only the owner changes them.** A change is a dated line under "Changes", in the owner's words.
A design that misses one is **not finished**; nobody lowers a number here to make a design pass. Where another file disagrees, this page wins.

| # | Requirement | How it is judged | Now |
|---|---|---|---|
| H1 | **1800 W** from the wall at 120 V | With the reference pan, held 10 minutes: at least 1710 W (1800 W less 5 %, the project's older `PWR-02`), never above 15.0 A | On paper: 1754 W typically, 1710 W in 98 % of cases. **Not met with the flat sensor for a pot that starts over about 45 °C:** the empty-pan guard then gives about 100 W; from cold, full power comes after 3 to 7.5 minutes, 2 kg of water gets its 10 minutes in only 69 of 120 modelled cooks, and 1.5 kg stays at the boil for about 8 minutes (`OPEN.md` R13). Nothing built |
| H2 | **1200 W or more with every suitable pan** | Any flat pan a magnet holds firmly, base 180 mm or more | **Not quite, on paper:** 98 to 99 % of pans |
| H3 | **Order, assemble, turn on** | Boards arrive from JLCPCB with all their parts fitted; what is left is bought parts, wiring and hand tools | Designed, not built |
| H4 | **We wind the coil ourselves**, on our own jig | `coil` | Coil and jig designed, turn count settled. Not wound |
| H5 | **It has its own box and glass** | `enclosure` | Designed for 28 A and this board: 367 x 399 x 122 mm. Not built |
| H6 | **Parity or near parity with a Breville Control Freak** | `PARITY.md`, row by row against its published figures | Power, size, timer and probe control near, on paper. The sprung sensor for 250 °C is drawn into the box but not made, and its software limit is locked until a review's findings are solved (`PARITY.md` Q5); noise is unmeasured; spill protection is drawn, and was redrawn after each of three outside reviews found gaps in it, last on 2026-12-27; never wetted |
| H7 | **The case is easy to clean first, easy to make second;** looks come after both | Clean: no groove, slot or tight inside corner on top that a cloth over a finger does not wipe out. Make: fewest parts, processes and tight fits; flat cut sheets and prints before milling. Looks: no sharp corners, no raised rim, no detail that has no job. **The knob is on the right,** as the cook sees it | **Not met by today's box:** its rail and glass joint catch dirt. Concept B2 wipes clean on paper, but the owner turned it down for its rim; the owner prefers the rimless forms drawn since; none is chosen yet, and the insides come first |

Owner's words, 2026-12-23: H1 and H2, "minimum 1200 w to match a realistic induction cooker, ideally 1800 w", then "these are hard requirements" about the 1800 W changes.
H3, "ordering and assembling and turning on to just go". H4 and H5, "we're going to wind our own coil and need to work on a jig for that in parallel to this as well as the enclosure and glass".

**Set by Claude, not the owner; correct them if wrong:** the 5 % and the 10 minutes; the reference pan (cast iron, flat, 220 mm base); what counts as a suitable pan.
Commercial ratings are also given for a good pan: no 15 A cooker draws 1800 W with every pan.

**Always applies:** a qualified reviewer signs before mains, and no safety limit is relaxed to reach a number here without the owner being told which one.

**Not requirements unless the owner adds them:** sale or certification, other mains voltages.

## Changes

- 2026-12-29: H7, the knob is on the right. Owner: "Knob should be right handed", and of the rimless forms: "Redesigns are better".
- 2026-12-28: H7 added. Owner: "we need to definitely focus on ease of cleaning in the design and complement with ease of manufacturing". How it is judged is Claude's wording.
- 2026-12-28: H7, looks. Owner: "i also don't like the sharp corners".
- 2026-12-28: H7, looks, after concept B2. Owner: the rim "feels weird and excessive"; focus on "stripping away excessive detail and just making it a bit more beautiful and clean".
- 2026-12-23: H6 added. Owner: "keep pushing on this until it's at parity or near parity with a breville control freak". That brings in cooking up to 250 °C, so frying is no longer excluded; it still needs the sprung sensor and the reviewer first.
- 2026-12-23: page created. 1800 W went from "ideally" to required.
