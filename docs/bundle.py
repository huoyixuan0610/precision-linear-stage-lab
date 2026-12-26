"""Combine validated numerical data for offline use without a web service."""
from pathlib import Path
import json,csv,hashlib
D=Path(__file__).resolve().parent
def read(path):return json.loads((D/path).read_text(encoding='utf-8'))
data={'drive':read('selection.json'),'guide':read('guide.json'),'audit':read('cad/audit.json')}
assert data['audit']['sha256']==hashlib.sha256((D/'cad/AX500.step').read_bytes()).hexdigest()
cad=json.loads((D/'assets/cad.js').read_text(encoding='utf-8').strip()[len('window.CAD='):-1])
assert len(cad['instances'])==data['audit']['solids']
assert len(cad['parts'])==data['audit']['prototypes']
assert all(not m['conflicts'] for m in data['audit']['nominal'])
assert data['guide']['geometry']['end_clearance_mm']==data['audit']['margins_mm']['rail_end']
assert data['drive']['design']['coupling_j']==1.3e-5
def close(a,b): return abs(a-b)<1e-8
assert all(close(sum(p['count'] for p in cad['parts'].values()),k) for k in [125])
holes=list(csv.DictReader((D/'cad/holes.csv').open(encoding='utf-8-sig')))
assert set(map(tuple,data['guide']['geometry']['table_holes_xy_mm']))=={(float(r['x_mm']),float(r['y_mm'])) for r in holes if '滑块' in r['note']}
data['plate']=read('plate.json')
assert data['plate']['baseline']['elements']==9984 and data['plate']['thickness_mm']==22
(D/'assets/data.js').write_text('window.SPEC='+json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+';\n',encoding='utf-8')
print('PASS offline tables, STEP identity, CAD and rating consistency')
