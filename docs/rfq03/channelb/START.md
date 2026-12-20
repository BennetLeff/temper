# Temper bus observer · RFQ 03 · schematic study only

**Keep stage15b and R8-VIA disconnected. Hold powered tests and manufacturing.** This experiment changes the power board. There is no matching PCB or controller.

Open section.kicad_sch in KiCad 10.0.4. Find F2 and U70–U72 in the last three rows. PS1 supplies a separate observer. Both supplies still share SELV ground. The threshold output and health line have no consumer. The bus can be charged when the threshold output is low. No interlock may treat that state as permission.

BR1.2 and J3.1 are deliberately open. WINDOW is pulled down. No power interrupter or independent sequencer is installed. J4.1 is advisory. An observed trip or open command cannot establish isolation.

The archive includes the compiled source files and a frozen Atopile export with private sheet paths removed. Use docs/rfq03/channelb/check.sh --archive from the repository for live KiCad verification without the Atopile cache. See docs/rfq03/channelb/README.md for the full build, limitations and unresolved decisions. No assembly or fabrication outputs are included.
