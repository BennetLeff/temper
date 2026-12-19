"""Transport native KiCad XML to two simple tables for the Rust verifier."""
from xml.etree import ElementTree as ET
from pathlib import Path
import sys
doc=ET.parse(sys.argv[1])
with Path('xml-pins.tsv').open('w') as f:
    for net in doc.findall('./nets/net'):
        for p in net.findall('node'):
            print(p.get('ref')+'.'+p.get('pin'),net.get('name'),sep='\t',file=f)
with Path('xml-parts.tsv').open('w') as f:
    for c in doc.findall('./components/comp'):
        print(c.get('ref'),c.findtext('value'),c.findtext('footprint'),sep='\t',file=f)
