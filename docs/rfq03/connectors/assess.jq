# This is a replay of the pinned R43 trial. Verify the measurements underneath
# the reported statuses. All limits below come from the pinned PS3 checkers.
def numeric: type == "number" and isfinite;
def cents: (. * 100 | round);
def measured: numeric and . >= 0 and (. == (cents / 100));
def limits: {
  DC_block_to_HOT:8, DC_block_to_PS3_AC_wiring:8, AC_block_to_other_HOT:3.2,
  AC_block_to_SELV:8, J13_pair_to_HOT:8, J11_lead_to_SELV:8,
  bracket_to_native21_parts:2, J11_anchor_to_native21_parts:2,
  plate_nuts_to_native21_parts:2, J13_barrier_to_native21_parts:2,
  J13_barrier_to_controller_parts:2
};
def rules_ok:
  .rows as $rows |
  ($rows | type=="object" and length==18) and
  ($rows | map_values(select(.limit_mm != null) | .limit_mm)) == limits and
  all(limits | keys[]; $rows[.] | .pass==true and (.mm | measured) and .mm >= .limit_mm);

def ac: "harness_mains_J11_to_PS3_AC";
def dc: "harness_PS3_DC_to_controller_J13";
def ends: {
  T_J11:["J11 (native-21)", ac, "SELV", "electronics_PS3_J11_anchor"],
  T_AC:["PS3 AC block", ac, "SELV", "electronics_PS3_bracket"],
  T_DC:["PS3 DC block", dc, "HOT", "electronics_PS3_bracket"],
  T_J13:["controller J13", dc, "HOT", "electronics_J13_barrier"]
};
def retention_ok:
  . as $r |
  .limit_mm==8 and (.ties|keys)==(ends|keys) and
  (.terminals|map(.nearest_tie)|sort)==(ends|keys) and
  all(.terminals[];
    .nearest_tie as $id | $r.ties[$id] as $t |
    [.terminal,.cable,.forbidden_class,$t.anchor] == ends[$id] and
    .cable==$t.cable and .passes==true and
    ([.reach_mm,.margin_mm,.tie_to_class_mm] | all(measured)) and
    .tie_to_class_mm >= .reach_mm + 8 and
    # Reach is rounded to 0.1 mm, the other two quantities to 0.01 mm.
    (((.tie_to_class_mm - .reach_mm - 8 - .margin_mm) | cents | abs) <= 6) and
    ($t | .slots_open==true and .web_between_slots_solid==true and .gap_ok==true and
      (.strap_loop_estimate_mm | measured and .>0 and .<=80) and
      (.cable_to_anchor_gap_mm | measured and .>=0.3 and .<=(if $id=="T_J13" then 5 else 3 end)))) and
  all([ac,dc][];
    . as $id | $r.cables[$id] as $c | $r.spacing[$id] as $s |
    $c.bend_rule_mm==(if $id==ac then 11.6 else 8.4 end) and
    ($c.tightest_bend_mm | measured and . >= $c.bend_rule_mm) and
    $s.droop_headroom_flag==false and ($s.span_surface_clearance_mm|measured and .>=3));

# Validate every sample, including the order and the minimum, before trusting
# any whole-span summary. Compare hundredths to avoid a binary rounding error.
def survey_ok($span):
  . as $s | .samples as $samples |
  .span.from=="T_J11" and .span.to=="T_AC" and .span.step_mm==2 and
  .span.cable_mm==$span.longest_span_mm and .span.samples==159 and
  ($samples|type=="array" and length==159) and
  .limit_mm==8 and .droop_headroom_assumed_mm==$span.span_surface_clearance_mm and
  .selv_within_limit_after_droop==[] and
  (all(range(159); . as $i | $samples[$i] |
      .s_mm == 2*$i and (.selv.mm | measured) and
      (.selv.mm|cents) - ($s.droop_headroom_assumed_mm|cents) >= 800)) and
  (($samples|map(.selv.mm)|min) as $minimum |
    $s.min_selv_clearance_mm==$minimum and $s.per_class.selv.min_clearance_mm==$minimum and
    ($s.selv_clearance_after_worst_droop_mm | measured) and
    ($s.selv_clearance_after_worst_droop_mm|cents) == ($minimum|cents) - ($s.droop_headroom_assumed_mm|cents));

# Reject invalid headroom before using it in the project's droop subtraction.
.[0] as $r | .[1] as $c | .[2] as $s |
$r.spacing.harness_mains_J11_to_PS3_AC as $span |
$r.cables.harness_mains_J11_to_PS3_AC as $cable |
if ($span.span_surface_clearance_mm | type) != "number" or $span.span_surface_clearance_mm < 3
then error("insufficient span clearance") else . end |
$c.rows.J11_lead_to_SELV.mm as $lead |
$r.mains_lead_to_wifi_coax_mm as $coax |
([$r.terminals[] | select(.terminal=="controller J13") | .geodesic_round_barrier] | first) as $j13 |
if ([$lead, $coax] | any(measured|not)) or
   (([$lead,$coax] | min | cents) - ($span.span_surface_clearance_mm|cents)) < 800
then error("insufficient whole-lead clearance") else . end |
if length!=3 or ($c|rules_ok|not) then error("invalid clearance evidence")
elif ($r|retention_ok|not) then error("invalid retention evidence")
elif ($s|survey_ok($span)|not) then error("invalid span evidence")
else . end |
select($j13.status=="PASS" and $j13.no_J13_tie_tether.all_HOT_parts.passes==false and
    $r.status=="PASS" and $r.blocked==[] and $c.status=="PASS") |
{route:$cable, tie:$r.ties.T_J11, anchor:$c.rows.J11_anchor_to_native21_parts,
 terminal_margins_mm:[$r.terminals[]|{terminal,margin_mm}], span:$s.span,
 available_mm:$s.droop_headroom_assumed_mm, sampled_min_mm:$s.min_selv_clearance_mm,
 after_droop_mm:$s.selv_clearance_after_worst_droop_mm,
 whole_lead_mm:$lead, coax_mm:$coax,
 whole_lead_after_droop_mm:(((([$lead,$coax] | min) - $span.span_surface_clearance_mm)*100 | round)/100),
 no_J13_tie:$j13.no_J13_tie_tether.all_HOT_parts,
 rules:($c.rows | with_entries(select(.value.limit_mm!=null)) )}
