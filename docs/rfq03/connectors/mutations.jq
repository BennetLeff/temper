# Emit one changed set of reports per line. Leave the producer's PASS in place.
. as $base |
(range(159) as $i | .[2].samples[$i].selv.mm=0),
(.[1].rows | to_entries[] | select(.value.limit_mm!=null) | .key as $k |
  $base | (.[1].rows.replacement=.[1].rows[$k] | del(.[1].rows[$k])),
          (.[1].rows[$k].limit_mm=0),
          (.[1].rows[$k].mm=0)),
(range(4) as $i | (.[0].terminals[$i].margin_mm= -1), (.[0].terminals[$i].tie_to_class_mm=0)),
(.[0].ties | keys[] as $k | $base | .[0].ties[$k].cable_to_anchor_gap_mm=10),
(.[2].samples[42]=.[2].samples[41]),
(.[2].samples[20].selv.mm="16.54"),
(del(.[2].samples[100].selv.mm)),
(.[2].min_selv_clearance_mm=20),
(.[2].selv_clearance_after_worst_droop_mm=20),
(.[0].terminals[0]=.[0].terminals[1]),
(.[0].cables.harness_PS3_DC_to_controller_J13.tightest_bend_mm=8.39),
(.[0].spacing.harness_PS3_DC_to_controller_J13.span_surface_clearance_mm=2.99)
