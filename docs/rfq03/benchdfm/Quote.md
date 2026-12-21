# Bare-board quote · 20 December 2026, Mexico City

**Conditional-Go for supplier DFM.** These are the settled prices in the [JLCPCB quote form](https://jlcpcb.com/quote) without uploading the job. Display currency USD. No order, part reservation, supplier acceptance or saved quote. Five copies of a single rectangular design were used for comparison. The form showed 3–4 production days. Shipping, tax, assembly and any corrections after artwork review are extra.

| Five boards | Total | Per board | Decision |
| --- | ---: | ---: | --- |
| Standard holes | $244.50 | $48.90 | Request this first. Inspect before population. |
| Press-Fit Hole ±0.05 mm | $291.25 | $58.25 | $46.75 extra. Ask whether the service can cover just the 20 soldered connector holes. |

## Reproduce the configuration

1. Choose one design, single PCB, 290 × 190 mm, qty 5, four layers, 1.6 mm, green solder mask, white legend, lead-free ENIG with 1 µin gold. Standard outline tolerance ±0.2 mm, no controlled impedance. Remove the order mark. Select full flying-probe test.
2. Specify **2 oz outer and 2 oz inner**, Nan Ya NP-155F, **JLC041622-7628**. The displayed 70/61/61/70 µm copper and 500 µm core agree with the CAD nominal entries. Each side uses 7628 + 2116 + 2116 at 218 + 124 + 93.5 = 435.5 µm. Confirm actual process minima separately. This stack requires Standard rather than Economic assembly in the form.
3. Select **Epoxy Filled & Capped**. The form selects horizontal electroless plating. Retain the default minimum via option 0.3/(0.4 or 0.45) mm. Confirm selective processing, larger-via covering and actual mask webs from CAM. The combined options priced successfully. This does not prove that the supplier can process these particular drills.
4. Select **Confirm Production File → Yes** and check **Do not confirm automatically**. Otherwise the form allows automatic acceptance after 48 hours. Check both settings again at submission. Leave Press-Fit Hole off for the first price. For the second, the displayed round-hole service range is 0.55–2.00 mm on multilayer ENIG. Identify J11.1–12 Ø1.020 and J12.1–8 Ø0.950 individually. Both headers use solder.
5. After permission, submit only Bench1-Bare-HOLD.zip for fabrication review with Fabrication.md and the note below. Compare all returned copper and mask plots, drill selections and stack with the original. Use J11.tsv and the 14 sections in the parent review for independent checks. Requote after any change.

| Standard breakdown | USD | Standard breakdown | USD |
| --- | ---: | --- | ---: |
| Engineering | 25.00 | Via covering | 23.38 |
| Stack | 18.82 | ENIG | 23.00 |
| Material | 10.27 | Outer copper | 51.40 |
| Inner copper | 53.59 | Board | 34.00 |
| Via plating method | 3.99 | Production proof | 1.05 |

## Supplier note

Please quote the attached artwork as drawn with stack JLC041622-7628 and 2 oz copper on all four layers. Epoxy fill, planarize and copper-cap all 1,108 Ø0.30 mm vias. Exclude the ten Ø0.80 mm vias and every component hole, slot and NPTH from filling. Confirm the larger via treatment, 0.20 mm mask webs, standard thickness range and finished holes. Price ±0.05 mm separately on the 20 J11/J12 soldered PTHs.

If J11 falls below your ring requirement, please plot a 0.015 mm outward copper offset on the twelve J11 lands only, all four layers, to 1.530 mm. Retain pin 1 shape, pad centres, mask, Ø1.020 mm holes and all other artwork unchanged. Please provide production plots, drill and stack details and proposed deviations for manual approval. Do not start manufacture automatically.

[Published process limits](https://jlcpcb.com/capabilities/Capabilities?type=1) · [Terminal thickness limits](https://www.we-online.com/components/products/datasheet/74650074.pdf)
