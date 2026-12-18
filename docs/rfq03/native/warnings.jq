# Compare unordered item pairs with the desktop text report and earlier JSON runs.
def require($ok; $problem): if $ok then . else error($problem) end;
def item:
  capture("^    @\\((?<x>-?[0-9.]+) mm, (?<y>-?[0-9.]+) mm\\): (?<name>.+)$")
  | if (.name | startswith("Reference field of ")) then
      .ref = (.name | ltrimstr("Reference field of "))
    else . end;
def marker:
  split("\n")
  | require(length==4 and (.[1] | endswith("; warning")); "unexpected DRC entry")
  | {kind:(.[0] | split("]")[0]), items:([.[2],.[3]] | map(item) | sort_by(.ref == null))}
  | require((.items|length)==2 and .items[0].ref != null; "unmapped marker");
def coords($p):
  if .ref then $p[.ref] | require(.layer and (.at|length)==2; "unknown label")
    | [.layer, .at[]]
  else ["","",""] end;

def describe:
  {name:.description,x:.pos.x,y:.pos.y,uuid}
  | if (.name|startswith("Reference field of ")) then .ref=(.name|ltrimstr("Reference field of ")) else . end;
def identity: [.type, (.items|map(.uuid)|sort)] | tojson;
def gui_identity:
  # U4 is rotated -90 degrees. The two versions report opposite top corners of its one silk rectangle.
  [.kind, (.items | map([.name, (if .name=="Rectangle of U4 on F.Silkscreen"
     and (.x|tonumber)==107.035 and (.y|tonumber)==117.14 then 100.965 else (.x|tonumber) end | .*10000|round),
     (.y|tonumber|.*10000|round)]) | sort)] | tojson;

$places[0].references as $p
| $desktop
| require(($p | length)==446 and
          ([$p | to_entries[] | select(.key|startswith("TP")) | .value.layer] | sort | group_by(.) | map([.[0],length])) ==
            [["B.SilkS",47],["F.SilkS",12]]; "test point coverage changed")
| require(contains("** Found 404 DRC violations **") and contains("** Found 0 unconnected pads **")
          and contains("** Found 0 Footprint errors **"); "wrong board result")
| split("\n\n** Found 0 unconnected pads **")[0]
| split("\n[")[1:] | map(marker)
| require((group_by(.kind)|map([.[0].kind,length]))==
            [["silk_edge_clearance",6],["silk_over_copper",199],["silk_overlap",199]]; "unexpected counts")
| require(([.[].items[1].ref | select(.)]|length)==38; "changed label pairs")
| ([.[].items[].ref | select(.)] | unique) as $refs
| require(($refs | length)==184 and
          ([$refs[] | $p[.].layer] | group_by(.) | map([.[0],length])) ==
             [["F.Fab",37],["F.SilkS",147]]; "changed label destinations")
| (to_entries | map({key:(.value|gui_identity),value:(.key+1)}) | from_entries) as $gui
| require(($gui|length)==404; "desktop identity collision")
| ($historic | map(.violations | map(identity) | sort) | unique) as $old
| require(($old|length)==1 and ($old[0]|length)==404; "archived runs disagree")
| ($old[0] | map({key:.,value:true}) | from_entries) as $prior
| [inputs | .violations[]]
| group_by(identity) | map(
    require(length==1 or length==4; "incomplete group coverage")
    | .[0] | {kind:.type,items:(.items|map(describe)|sort_by([.ref==null,.uuid])),pilot:($prior[identity]//false)}
    | require((.items|length)==2 and .items[0].ref!=null; "unmapped object")
    | .desktop=($gui[gui_identity]//0))
| require((group_by(.kind)|map([.[0].kind,length]))==
  [["silk_edge_clearance",6],["silk_over_copper",294],["silk_overlap",239]]; "different collision set")
| require(([.[].desktop|select(.>0)]|sort)==[range(1;405)] and
          ([.[]|select(.pilot)]|length)==404 and
          ([.[]|select(.pilot and .desktop>0)]|length)==333; "prior markers missing")
| ([.[].items[].ref | select(.)] | unique) as $labels
| require(($labels|length)==226 and
  ([$labels[]|$p[.].layer]|group_by(.)|map([.[0],length]))==
   [["B.SilkS",21],["F.Fab",39],["F.SilkS",166]]; "wrong affected label count")
| sort_by([.desktop==0,.desktop,.kind,.items[0].ref,.items[1].uuid])
| (["desktop_row","pilot_r5","rule","label","x_mm","y_mm","new_layer","new_x_mm","new_y_mm",
    "other_item","other_x_mm","other_y_mm","other_new_layer","other_new_x_mm","other_new_y_mm",
    "label_uuid","other_uuid"],
   (.[] | .items as [$a,$b] |
      [(if .desktop>0 then .desktop else "" end),.pilot,.kind,$a.ref,$a.x,$a.y] + ($a|coords($p)) +
      [$b.name,$b.x,$b.y] + ($b|coords($p)) + [$a.uuid,$b.uuid])) | @tsv
