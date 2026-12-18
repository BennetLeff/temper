"""Run from check.sh. The input fixtures below are entirely synthetic."""
import csv
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit


def probe(mode, lines, status=0):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'fixture.tsv'
        path.write_text('\n'.join(lines) + '\n')
        result = subprocess.run([sys.executable, '-IB', 'fit.py', mode, str(path)],
                                text=True, capture_output=True)
        fit.require(result.returncode == status, result.stdout + result.stderr)
        return result.stdout


rows = fit.sources()
ideal = ['\t'.join(fit.INSERT)]
bad = ideal.copy()
rear = ['\t'.join(fit.REAR)]
model = {}
a = math.pi / 360
half = .32 * (math.sin(a) + math.cos(a))
for pin, p in fit.pins_of(rows):
    x, y = p.real, p.imag
    def row(off):
        return '\t'.join(map(str, [pin, x+off, y+off, .95, x, y, .64, .64, 0]))
    ideal.append(row(0))
    bad.append(row(.035 if pin.endswith('.2') else 0))
    if pin.startswith('J3.'):
        bend = .300 if pin in ('J3.1', 'J3.4') else 0
        box = [x-half, x+half, y-half-bend, y+half, .1]
        rear.append('\t'.join(map(str, [pin, *box])))
        for part, gap in fit.gaps(box).items():
            model[part, pin[-1]] = gap

fit.require(probe('--insert', ideal).count('\tWITNESS') == 6, 'centered trial')
fit.require(probe('--insert', bad, 1).count('NO_WITNESS') == 6, 'diagonal trial')
fit.require(probe('--rear', rear).count('CLEAR') == 4, 'rear trial')
more = [line.replace('\t0.1', '\t0.111') for line in rear]
fit.require('J3.4\tC44' in probe('--rear', more, 1), 'rear control')
for mode, trial in [('--insert', ideal), ('--rear', rear)]:
    probe(mode, trial[:-1], 2)
    probe(mode, trial+[trial[1]], 2)
    for invalid in ('nan', 'inf', '-0.01'):
        probe(mode, trial[:-1]+[trial[-1].rsplit('\t', 1)[0]+'\t'+invalid], 2)
    template = subprocess.check_output([sys.executable, '-IB', 'fit.py', mode, 'template'], text=True)
    probe(mode, template.splitlines(), 2)

with (fit.SRC / 'shifted/tails.tsv').open() as f:
    archived = {(r['smd'], r['post']): float(r['after_0.100']) for r in csv.DictReader(f, delimiter='\t')}
fit.require(len(model) == 32 and model.keys() == archived.keys(), 'rear pair identity')
deltas = [archived[key] - value for key, value in model.items()]
fit.require(0 < min(deltas) and max(deltas) < .000002, 'rear enclosures')
fit.require(min(model, key=model.get) == ('C44','4') and
            abs(min(model.values()) - 1.010765154) < 1e-9, 'limiting rear gap')
# Two offset extremes require a nonzero compromise translation.
witness = fit.insertion([(x, 0, .95, 0, 0, .64, .64, .001) for x in (0, .05)])
fit.require(witness and abs(witness[0] - .025) < 1e-9, 'joint translation')
fit.require(fit.insertion([(0, 0, .90, 0, 0, .64, .64, 0)]) is None, 'undersize bore')
fit.require(fit.insertion([(0, 0, 1, 0, 0, .64, .94, 0)]) is None, 'bent envelope')
print('U638 verified 31 nominal centers and 12 outer bends across six rows.')
print('U639 rejected all six diagonal trials. Six centered rows and a shared translation passed.')
print('U640 verified 32 rear pairs. The minimum is %.9f mm at C44 to J3.4.' % min(model.values()))
print('Twelve malformed inputs and three clearance controls rejected. No physical fit established.')
