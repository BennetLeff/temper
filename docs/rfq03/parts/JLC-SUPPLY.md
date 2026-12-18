# Temper RFQ 03 · Controller sourcing questions

**Feasibility and pricing only.** This supplements the original RFQ 03 inquiry and assembly questions for the unchanged Temper-RFQ03-QUOTE-ONLY.zip, SHA-256 `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`. Please do not order or reserve components, substitute parts, modify files, fabricate or assemble boards.

Please quote the following parts for three assembled controllers. Each requires three fitted devices plus your applicable loading and attrition allowance.

| Reference | Requested manufacturer and ordering code | Quotation request |
|---|---|---|
| U14 | Analog Devices AD8436ARQZ-R7, C495329 | Confirm availability. If unavailable from JLC inventory, please quote this exact suffix through an authorized source. One lead is DigiKey 505-AD8436ARQZ-R7CT-ND. Please confirm accepted packing and cut-tape requirements. |
| U21 | Texas Instruments TPS3823A-33DBVR, C702191 | Quote this part first. As a separate price option only, please complete the original u21.tsv for TPS3823A-33DBVRG4. One lead is Mouser 595-PS3823A-33DBVRG4. The G4 option needs written approval. Exclude non-A variants. Please confirm the finish, lot label and tape orientation. |
| U34 | Texas Instruments TPS389001DSER, C1509297 | Check the exact code for the whole lot plus losses. If unavailable, please quote an authorized source and confirm whether Mouser 595-TPS389001DSER on MouseReel is acceptable. No alternate suffix. |

For each route, please identify the manufacturer, full suffix, source and traceability, library code, packing, minimum order, required extra quantity, total quantity, lead time and itemized cost. Please return numbered production overlays showing the actual pick origin, orientation and all contacts for each proposed library code.

For U21 please confirm heel and toe coverage, placement limits, stencil thickness, mask expansion and actual aperture cuts. Can you hold paste registration within 33 µm radially relative to both copper and mask independently? This is a feasibility question only. Leave the submitted files unchanged.

For U34 please show the pin 1 orientation on the supplied tape and how it maps to the top-side placement. Confirm the exposed widths on mask-defined pins 1–3, the mask clearance on pins 4–6 and paste transfer on both sides. Please identify the via fill and cap process and the registration limit where the via reaches the pin 6 mask opening.

These are board land centers in millimetres, top view, Y increasing downward. Keep the submitted placement file unchanged during review.

| Component | Pin | X | Y down |
|---|---:|---:|---:|
| U14 | 1 | 44.3625 | 76.1425 |
| U14 | 2 | 44.3625 | 76.7775 |
| U14 | 3 | 44.3625 | 77.4125 |
| U14 | 4 | 44.3625 | 78.0475 |
| U14 | 5 | 44.3625 | 78.6825 |
| U14 | 6 | 44.3625 | 79.3175 |
| U14 | 7 | 44.3625 | 79.9525 |
| U14 | 8 | 44.3625 | 80.5875 |
| U14 | 9 | 44.3625 | 81.2225 |
| U14 | 10 | 44.3625 | 81.8575 |
| U14 | 11 | 49.6375 | 81.8575 |
| U14 | 12 | 49.6375 | 81.2225 |
| U14 | 13 | 49.6375 | 80.5875 |
| U14 | 14 | 49.6375 | 79.9525 |
| U14 | 15 | 49.6375 | 79.3175 |
| U14 | 16 | 49.6375 | 78.6825 |
| U14 | 17 | 49.6375 | 78.0475 |
| U14 | 18 | 49.6375 | 77.4125 |
| U14 | 19 | 49.6375 | 76.7775 |
| U14 | 20 | 49.6375 | 76.1425 |
| U21 | 1 | 46.8625 | 49.5500 |
| U21 | 2 | 46.8625 | 50.5000 |
| U21 | 3 | 46.8625 | 51.4500 |
| U21 | 4 | 49.1375 | 51.4500 |
| U21 | 5 | 49.1375 | 49.5500 |
| U34 | 1 | 181.4500 | 32.0000 |
| U34 | 2 | 181.4000 | 32.5000 |
| U34 | 3 | 181.4000 | 33.0000 |
| U34 | 4 | 182.6000 | 33.0000 |
| U34 | 5 | 182.6000 | 32.5000 |
| U34 | 6 | 182.6000 | 32.0000 |

Please complete the original requirements.tsv for the three jobs, with separate top and bottom allowances. Check UI U2 C2877606 and controller U3 C1850327 after those allowances. Flag any shortage or packaging exception for review before taking action.
