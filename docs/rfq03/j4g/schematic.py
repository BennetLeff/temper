"""Append the G schematic to a disposable, pinned F schematic. No G layout."""
import runpy
import sys
from pathlib import Path
from uuid import UUID, uuid5

here = Path(__file__).resolve().parent
extras = Path(sys.argv[1]) if len(sys.argv)>1 else None
root = '333dfbd3-34f7-529a-9e72-7310ff2d001b'
def uid(tag):
    return str(uuid5(UUID(root), 'j4-g/' + tag))
def insert(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

sch=Path('section.kicad_sch')
lib=Path('native21.kicad_sym')
assert not Path('section.kicad_pcb').exists()
s=insert(sch.read_text(),'J4-F STUDY ONLY - DO NOT BUILD','J4-G4 SCHEMATIC ONLY - DO NOT BUILD')
s=insert(s,'2160 1950','2160 2600')
for old,new,xy in [
    ('v3v3','g_feedback_en','1140.4600 1397.0000'),
    ('j4_arm','j4_arm_b','1140.4600 1620.5200'),
    ('pwm_ha','g_ha','1076.9600 162.5600'),('pwm_la','g_la','1076.9600 167.6400'),
    ('pwm_hb','g_hb','1191.2600 162.5600'),('pwm_lb','g_lb','1191.2600 167.6400'),
    ('leg_a-driver_dis','leg_a-raw_dis','1107.4400 1000.7600'),
    ('leg_b-driver_dis','leg_b-raw_dis','1221.7400 1000.7600'),
]:
    tag=f'global_label "{old}" (shape bidirectional) (at {xy} '
    s=insert(s,tag,tag.replace(old,new))
if extras:
    s=insert(s,'J4-G4 SCHEMATIC ONLY','J4-H SUPERVISOR STUDY ONLY')
    s=insert(s,'2160 2600','2160 3700')
names={'RESET_N':'~{RESET}','CEXT':'Cext','REXT':'RCext','Q_N':'~{Q}','CLR_N':'~{CLR}','PRE_N':'~{PRE}'}
rows=[]
lines=(here/'parts.tsv').read_text().splitlines()
if extras:
    # Replace the three external stimulus ports. Preserve TP104-106.
    lines=[line for line in lines if line.split()[0] not in {'TP101','TP102','TP103'}]
    lines=[line.replace('\tg_pass\t','\th_mask_ready\t') if line.startswith('U80\t') else line for line in lines]
    lines+=extras.read_text().splitlines()
if len(sys.argv) == 3:
    s=insert(s,'J4-H SUPERVISOR STUDY ONLY','J4-I SUPERVISOR STUDY ONLY')
    s=insert(s,'2160 3700','2160 4400')
    by_ref={line.split()[0]:line for line in lines}
    del by_ref['C223']
    for line in Path(sys.argv[2]).read_text().splitlines():
        by_ref[line.split()[0]]=line
    lines=by_ref.values()
for line in lines:
    ref,mpn,fp,_,labels,*nets=line.split()
    pins=[names.get(k,k) for k in labels.split(',')]
    rows.append((ref,mpn,fp,pins,nets))
append=runpy.run_path(str(here.parent/'j4f/symbols.py'))['append_sheet']
append(s,lib,sch,rows,root,uid,insert,offset=54)
fp=Path('fp-lib-table')
fp.write_text(fp.read_text().rstrip()[:-1]+'\n  (lib (name "TestPoint")(type "KiCad")(uri "${KIPRJMOD}/candidate-libs/TestPoint.pretty")(options "")(descr "Review fixture points only"))\n)\n')
