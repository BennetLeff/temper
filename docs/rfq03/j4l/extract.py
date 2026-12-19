"""Convert native XML and K reference JSON into TSV for the Rust verifier."""
from pathlib import Path
import json,sys
import xml.etree.ElementTree as ET
k,old,new=map(Path,sys.argv[1:])
saved=json.loads((k/'results/nets.json').read_text())
def write(name,parts,pins):
    with (new/(name+'.tsv')).open('w') as f:
        for ref,(mpn,fp) in sorted(parts.items()):
            print(ref,mpn,fp,sep='\t',file=f)
        for pin,net in sorted(pins.items()):
            print(pin,net,sep='\t',file=f)
def xml(name,path):
    root=ET.parse(path)
    comps=root.findall('./components/comp')
    parts={c.get('ref'):[c.findtext('value'),c.findtext('footprint')] for c in comps}
    assert len(parts)==len(comps)
    pins={}
    for n in root.findall('./nets/net'):
        for t in n.findall('node'):
            pin=t.get('ref')+'.'+t.get('pin')
            net=n.get('name')
            if t.get('pintype','').endswith('+no_connect') and net.startswith('unconnected-'):
                if pin.startswith('U') and int(pin[1:].split('.')[0]) >= (54 if name=='controller' else 196):
                    assert len(n.findall('node'))==1
                    net='-'
            assert pin not in pins
            pins[pin]=net
    write(name,parts,pins)
for board,key in [('controller','c'),('section','p')]:
    write(board+'-ref',**saved[key])
    xml(board,old/(board+'.xml'))
xml('study',new/'native.xml')
