# Bench 1 sourcing

All listings and pages were read on **2026-12-21**. Nothing was bought or submitted. Stock changes; re-read it before ordering.

`sh check.sh` reruns the offline checks (rustc, unzip, shasum). `sh live.sh C2095781 ...` re-reads LCSC/JLC stock and is not part of the check.

## Result

| Item | Result | Still open |
|---|---|---|
| R10/R12/R18/R20 | Vishay **CRCW12063R90FKEAHP**, C2095781 | Board temperature is assumed; land differs slightly from Vishay's |
| U71 | **No confirmed stock of either variant** | Lead only, or wait |
| 11 buffers | Preferred part has no confirmed stock; **SN74LVC1G17DBVT** does | JLC placement preview |
| Override tool | Built, with rejection tests | Run it again after copper adds rows |
| F1 | **KLDR015.TXP** | Does not coordinate with BR1; does not protect J1 |
| J1 | **Limit 10 A RMS** | Current Phoenix page refused |
| Thin lines | OK except U71, DBVR, T1 | T1 stock not re-read |

## 1. Gate resistors

CRCW12063R90FKEAHP: 3.9 ohm, 1%, 100 ppm/K, 1206. [Vishay sheet 20043](https://www.vishay.com/docs/20043/crcwhpe3.pdf), Rev 17-Mar-2026:

- 0.75 W at 70 C (needs thermal resistance of 110 K/W or less), falling linearly to zero at 155 C. 200 V.
- At 100 C: 0.485 W. 0.27 W is allowed up to about 124 C.
- Upper bound with all gate-loop power in one resistor (661 nC x 15-17 V x 60 kHz): 0.59-0.67 W, allowed up to about 79 C.
- Pulse: 15-17 V across 3.9 ohm is at most about 75 W for under 1 us. This is inside the 1206-HP continuous-pulse curve, read by eye.
- **Assumed:** 100 C local board temperature. Nobody has measured it.
- Land: Vishay shows gap 1.50, length 1.05, width 1.8 mm. The KiCad pads are gap 1.80, length 1.125, width 1.75 mm. A 3.1 +/-0.2 mm body overlaps each pad by 0.55-0.75 mm (bottom termination 0.45 +/-0.2 mm). Expected to solder (not tried); it is not Vishay's recommended land.
- Do not use RC1206FR-073R9L (0.25 W), or CRCW1206 without "HP" (0.25 W).

| Choice | Code | Own stock read | Note |
|---|---|---|---|
| CRCW12063R90FKEAHP (preferred) | C2095781 | JLC 118, LCSC 115 (min 5); DigiKey 17 | Need 30 |
| ESR18EZPF3R90 (ROHM) | C6040138 | JLC 4562, LCSC 4560 | [ROHM ESR](https://fscdn.rohm.com/en/products/databook/datasheet/passive/resistor/chip_resistor/esr-e.pdf) 2026.11 says 0.75 W; LCSC says 0.5 W; DigiKey says Not For New Designs; pulse rating not checked |
| CRCW12063R90JNEAHP (5%) | C3913461 | DigiKey 5688; JLC 0, LCSC 0 | Needs global sourcing |

## 2. U71 and the buffers

Buffers: U15, U24, U40, U59, U66, U90-U95.

| Part | Own stock | Lead (not stock) |
|---|---|---|
| AMC3311DWER (preferred; TI lists .A as identical) | DigiKey 0, JLC 0, LCSC 0 | LCSC "other supplier": 2000 in 5-7 business days, 20000 in 121-123. DigiKey: 1984 expected 2027-03-15 |
| AMC3311QDWERQ1 (fallback) | DigiKey 0, JLC 0, LCSC 0 | DigiKey: 933 expected 2027-01-21. LCSC other: 50 in 14-17 days |
| SN74LVC1G17DBVR (preferred) | DigiKey 0, JLC 0, LCSC 0 | LCSC other: 82450 in 3-5 days. DigiKey: 3000 expected 2027-01-25 |
| SN74LVC1G17DBVT (fallback, small reel) | **DigiKey 75167** | - |

Traceability: DigiKey is a TI-authorised distributor (general knowledge, not re-read today). LCSC "other supplier" offers showed no date code, lot or chain of custody; do not fit one in the isolation position (U71) without that evidence and JLC acceptance. TI part pages hide quantities behind a login and said out of stock. Mouser did not respond.

### Rotations

Recomputed by `rot.rs` from the board pads (PCB SHA-256 e1096a63...) and the pad records in `pads.tsv` (JLCEDA/EasyEDA library). Result in `rot.tsv`; worst pad error 0.32 mm, next angle at least 2 mm.

| Sites | KiCad | Held CPL | Preferred | Fallback |
|---|---|---|---|---|
| U71 | 180 | 180 | 180 | **90** (held - 90) |
| U15, U24, U40, U59, U66, U95 | 0 | 180 | 180 | **270** (held + 90) |
| U90-U94 | 90 | 270 | 270 | **0** (held + 90) |

This agrees with `benchsource`. One caveat: TI's sheets put pin 1 in the same tape quadrant within each pair (DBVR and DBVT: Q3; DWER and QDWERQ1: Q1). The 90 degree difference therefore comes only from how the two JLC library footprints are drawn. If JLC set its feeder from the reel instead, the angles would be equal. **Only the JLC placement preview settles it; check pin 1 on all twelve parts.**

TI: [LVC1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf), [AMC3311](https://www.ti.com/lit/ds/symlink/amc3311.pdf), [AMC3311-Q1](https://www.ti.com/lit/gpn/amc3311-q1).

## 3. Override tool

```
rustc --edition 2021 -O override.rs -o override
./override apply --bom Full-BOM.csv --cpl Full-CPL.csv \
  --choose u71=dwer --choose buffer=dbvr --choose gate=crcw1 --out-bom B.csv --out-cpl C.csv
./override verify --bom B.csv --cpl C.csv
```

Choices: `u71=dwer|q1`, `buffer=dbvr|dbvt`, `gate=crcw1|esr18|crcw5`. `corrected/` holds the preferred and all-fallback pairs made from today's archived BOM/CPL. **If another folder adds parts, rerun `apply` on its BOM/CPL; do not use `corrected/` as is.** Added rows are copied unchanged.

It refuses: MPN/rotation mismatch, missing or duplicated designators, BOM/CPL set differences, R24C2T25-R, CST3015 1:200/300/400, any buffer other than the two exact TI MPN and code pairs, the 0.25 W gate part, and a controlled part that moved or flipped. Moving a controlled part needs `sites.tsv` and `rot.tsv` updated.

Limits: U1/U2, U41/U42 and T1 rotations are only carried over from the archived CPL (no supplier record), as is the 5% resistor (two-pad, no polarity). U1/U2, U41/U42 and T1 have no JLC code in the BOM.

The R24C2T25-R ban is correct: its [sheet](https://static.chipdip.ru/lib/799/DOC044799885.pdf) (mirror, Rev 1-2024) gives 3 kVAC and 18-25 V total output (18 V is an output minimum, not the input). The [/R sheet](https://recom-power.com/pdf/Econoline/R24C2T25_R.pdf) gives 5 kVAC reinforced.

## 4. F1: Littelfuse KLDR015.TXP

15 A, Class CC, time delay, 600 VAC, 200 kA. Values from the Littelfuse KLDR sheet Rev 041416, via a [mirror](https://files.kempstoncontrols.com/files/c8d0be7a1511f5e00d0fd988bd0a430f/KLDR015.pdf) (littelfuse.com refused).

| Quantity | Value |
|---|---|
| Melting I2t / total clearing I2t | 200.5 / 2248 A2s (no test condition printed) |
| Power loss | 1.72 W at 15 A, 1.03 W at 12 A |
| 135% (20.25 A) | about 197 s (read from the average curve) |
| 200% (30 A) | about 30 s (same) |
| Other curve points | 45 A 8 s; 60 A 3.4 s; 75 A 1.7 s; 175 A 10 ms |
| Stock | DigiKey 1604; confirm single or pack of 10 |

The mirror sheet prints no 135%/200% limits and no curve tolerance. `ratings/Inlet.md` records 60 min maximum at 135% and 12 s minimum at 200% (for the 25 A size); not re-opened here.

Clips 01250003H ([sheet](https://datasheet.lcsc.com/datasheet/pdf/fdf710d3683722ddf5702ffadc611563.pdf?productCode=C223911)): 13/32 in, 30 A, slots 10.80 / 41.76 mm matching the footprint. No voltage rating and no Class CC rejection, so **any 10 x 38 mm fuse fits**. Label it.

| Part behind F1 | Limit | Does 15 A F1 cover it? |
|---|---|---|
| J1 | 10 A (below) | **No.** 20 A flows for minutes |
| Choke B82726S2203A020 ([TDK](https://www.tdk-electronics.tdk.com/inf/30/db/ind_2008/b82726s22x3.pdf)) | 20 A at 60 C | Continuous yes; short overloads not shown |
| BR1 GBJ2510-F ([Diodes](https://www.diodes.com/assets/Datasheets/ds21221.pdf)) | 25 A on a 250 x 250 x 20 mm plate; 350 A surge; 510 A2s | Continuous only with sinking. **Clearing I2t 2248 exceeds 510**: not coordinated for short circuit |
| Line copper (70 um, 2.64 mm neck) | rough IPC-2221 screen: 15 A gives about 49 K rise | Screen only; the copper folder owns this |

## 5. J1: Phoenix 1711725

From Phoenix's own catalogue page (dated 2016-03-28, [copy at LCSC](https://datasheet.lcsc.com/datasheet/pdf/6f5b62ff7ed24511940fa0361cb5cf25.pdf?productCode=C89120)); phoenixcontact.com refused:

| Approval | Group B | Group D |
|---|---|---|
| cULus Recognized, 300 V, AWG 30-12 | 15 A | 10 A |
| CSA, 300 V, AWG 28-12 | 10 A | 10 A |
| IEC (not a North American rating) | 24 A, 400 V | |

Use groups, from a secondary source ([Eaton spacing guide](https://media.digikey.com/pdf/Data%20Sheets/Eaton%20Bussmann%20(Save%20in%20Cooper%20Bussmann)/Power_Dist_Term_Blks_Spacing_Requirements.pdf); UL 1059 itself not opened): B is commercial appliances including business equipment; C general industrial; D industrial devices with limited ratings. The guide wants A, C or D for field wiring.

An open bench rig is not a listed appliance, and nothing shows Group B applies. **Use 10 A RMS total input**: about 1,026 W at 108 V, or 1,140 W at 120 V, both at PF 0.95. The proposed 1,440 W cap needs about 12.6 A at 120 V: lower the cap or change J1. F1 will not enforce 10 A.

## 6. Thin lines, five boards

`stock.tsv` has need, confirmed stock and leads per line. Spares are an assumption: chips max(10, 10%), other parts max(2, 10%), fuse 5.

| Line | Need | Confirmed | Lead only |
|---|---|---|---|
| T1 CST3015-100ED | 7 | **not read** (Coilcraft 403; no DigiKey result) | Coilcraft direct |
| U1/U2 | 12 | DigiKey 1668 | |
| U41/U42 | 12 | DigiKey 1143 | |
| D6-D9 | 30 | DigiKey 116793 (JLC 4) | |
| R83/R101/R116 | 25 | DigiKey 5958 (JLC 11) | |
| U36 | 7 | DigiKey 10564 (JLC 0) | |
| R175/R182/R187 | 25 | JLC 34, LCSC 20 (thin) | |

The other BOM lines that carry a JLC code showed enough JLC stock for five boards plus spares, except those above.

## Not shown or not reachable

phoenixcontact.com, littelfuse.com, Coilcraft, TME: HTTP 403. Mouser, Arrow: no response. No page showed lot or date codes. No approval or distributor page was saved into the repo; this file and `stock.tsv` are the record.
