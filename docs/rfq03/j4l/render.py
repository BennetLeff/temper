"""Render the TSV additions with K's box-symbol format. No PCB output."""
from pathlib import Path
import json, re, shutil, sys, uuid

base,out=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
parts=json.loads((base/'results/nets.json').read_text())['p']['parts']
names={'U87':'A GND B Y VCC C','U184':'A GND B Y VCC C',
       'U79':'CLK D ~{Q} GND Q ~{CLR} ~{PRE} VCC',
       'U116':'A B GND Y VCC','U81':'A B GND Y VCC',
       'U108':'A B GND Y VCC','C314':'1 2'}
spec={k:(parts[k],v) for k,v in names.items()}
def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'temper/j4l/'+key))
def rows(file):
    return [r.split('\t') for r in (here/file).read_text().splitlines()]
def render(board,project,prefix,lib,parts,edits,y0):
    d=out/board
    shutil.copytree(base/board,d,ignore=shutil.ignore_patterns('elec','ato.yaml','*.kicad_prl'))
    sch=d/(project+'.kicad_sch')
    sheet=sch.read_text()
    root=re.search(r'\(uuid "([^"]+)"',sheet)[1]
    sheet=re.sub(r'\(rev "[^"]+"\)','(rev "J4-L REVIEW ONLY - DO NOT BUILD")',sheet,count=1)
    sheet=re.sub(r'\(comment 1 "[^"]+"\)','(comment 1 "J4-K plus schematic-only L delta. No routed PCB.")',sheet,count=1)
    sheet=sheet.replace('2160 4400)','2160 4900)')
    for old,x,y,new in edits:
        key=f'(global_label "{old}" (shape bidirectional) (at {x} {y} '
        assert sheet.count(key)==1,key
        sheet=sheet.replace(key,key.replace('"'+old+'"','"'+new+'"'))
    libs=[]; objects=[]; expected=[]
    font='(effects (font (size 1.016 1.016)))'
    for i,(ref,kind,nets) in enumerate(parts):
        (mpn,fp),names=spec[kind]
        names=names.split()
        assert len(names)==len(nets)
        folder,part=fp.split(':')
        rel=Path(folder+'.pretty')/(part+'.kicad_mod')
        dst=d/('libs' if prefix=='Ctl' else 'candidate-libs')/rel
        if not dst.is_file():
            dst.parent.mkdir(exist_ok=True)
            src=base/'controller/libs'/rel
            shutil.copy(src,dst)
        pads=set(re.findall(r'\(pad\s+"(\d+)"',dst.read_text()))
        assert pads==set(map(str,range(1,len(nets)+1))), (ref,pads)
        expected.append('\t'.join([ref,mpn,fp,*nets]))
        label='Part_'+ref
        x=101.6+(i%10)*157.48
        y=y0+(i//10)*76.2
        pins=[]; inst=[]
        left=(len(nets)+1)//2
        for k,(name,net) in enumerate(zip(names,nets)):
            right=k>=left
            dx=17.78 if right else -17.78
            dy=((len(nets)-left-1)/2-(k-left) if right else (left-1)/2-k)*5.08
            role='passive' if name.isdigit() or name=='-' else 'power_in' if name in ('VCC','GND') else 'output' if name in ('Y','Q','~{Q}') else 'input'
            pins.append(f'(pin {role} line (at {dx} {dy:.2f} {180 if right else 0}) (length 2.54) (name "{name}" {font}) (number "{k+1}" {font}))')
            tag=f'{project}/{ref}/{k+1}'
            inst.append(f'(pin "{k+1}" (uuid "{uid(tag)}"))')
            loc=f'{x+dx:.2f} {y-dy:.2f}'
            if net=='-':
                objects.append(f'(no_connect (at {loc}) (uuid "{uid(tag+"nc")}"))')
            else:
                objects.append(f'(global_label "{net}" (shape bidirectional) (at {loc} {0 if right else 180}) (effects (font (size 1.016 1.016)) (justify {"left" if right else "right"})) (uuid "{uid(tag+"net")}"))')
        def prop(n,v,a,b,hide=''):
            return f'(property "{n}" "{v}" (at {a:.2f} {b:.2f} 0) (effects (font (size 1.27 1.27)) {hide}))'
        standard=' '.join([prop('Reference',ref[0],0,15.24),prop('Value',mpn,0,-15.24),prop('Footprint','',0,0,'hide'),prop('Datasheet','',0,0,'hide')])
        libs.append(f'''(symbol "{label}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)
{standard}
(symbol "{label}_0_1" (rectangle (start -15.24 -12.7) (end 15.24 12.7) (stroke (width 0.254) (type default)) (fill (type background))))
(symbol "{label}_1_1" {" ".join(pins)}))''')
        fields=' '.join([prop('Reference',ref,x,y-15.24),prop('Value',mpn,x,y+15.24),prop('Footprint',fp,x,y,'hide'),prop('Datasheet','',x,y,'hide')])
        objects.append(f'''(symbol (lib_id "{prefix}:{label}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid(project+ref)}")
{fields}
{" ".join(inst)}
(instances (project "{project}" (path "/{root}" (reference "{ref}") (unit 1)))))''')
    assert sheet.count('(lib_symbols ')==sheet.count('(sheet_instances ')==1
    text='\n'.join(libs)
    sheet=sheet.replace('(lib_symbols ','(lib_symbols '+"\n".join(librow.replace('(symbol "Part_',f'(symbol "{prefix}:Part_',1) for librow in libs)+'\n')
    sheet=sheet.replace('(sheet_instances ','\n'.join(objects)+'\n(sheet_instances ')
    sch.write_text(sheet)
    f=d/lib
    original=f.read_text()
    f.write_text(original.rstrip()[:-1]+'\n'+text+')\n')
    (out/(board+'.tsv')).write_text('\n'.join(expected)+'\n')

out.mkdir()
delta=[(ref,kind,nets.split()) for ref,kind,nets in rows('parts.tsv')]
edits=[(old,x,y,new) for _,old,x,y,new in rows('moves.tsv')]
render('power','section','Native21','native21.kicad_sym',delta,edits,4470.4)
