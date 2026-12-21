# Bench 1 · quotation review only

**HOLD · 20 December 2026.** No purchase, production, assembly, connection or powered test is authorized by this package. The outer archive is a review folder. Only Bench1-Bare-HOLD.zip contains bare-board CAM. Keep Fabrication.md with it. Assembly data are separate.

| Identity | SHA-256 |
| --- | --- |
| Selected hardware/CURRENT.tsv stage15b, outside this build | 9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94 |
| R8-VIA controller, outside this build | 6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea |
| Frozen U858 Bench 1 PCB | e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780 |
| Source study ZIP at 8bc81c432 | e15ac436ac1d081af74abe79371103fc5912ea1d5fafe4144b1b28ab67b4b1c9 |

Keep stage15b and R8-VIA disconnected. J4.1 on stage15b supplies 15 V into a logic position on the controller. The rectangular bench variant has a different interface. It is excluded from R43 and the controller RFQ.

## What closes this review

- Manufacturer confirmation for the unnumbered PS2 feature must agree with its unplated reservation and isolation. Any required bond or incompatible envelope reopens the design.
- Proceed to quotation using the standard thickness and drilled-hole options. Review the returned process, stack, via fill, mask and production artwork including either unchanged J11 or the bounded J11 CAM alternate in Fabrication.md. Require a preassembly measurement plan. A signed custom thickness band and a special ring waiver are unnecessary when using the compliant options.
- Assembler must reconcile drawings, clips, terminations, lead forming, cap/stencil process, exact order codes, stock and machine preview against assembly/Assembly.md and assembly/Land-review.md. U88 is fitted. C208 alone is DNP. Obtain engineering sign-off and separate purchase approval.

The production decision is separate from powered validation. A passed file check cannot establish current capacity, interruption, safe discharge or restart behaviour. Preserve the warning legend and net assignments. Only the bounded J11 option may differ in proposed supplier CAM.
