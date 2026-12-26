"""Independent mass budget using the moving set, not the whole model."""
from pathlib import Path
import csv,json
D=Path(__file__).resolve().parent
cad=json.loads((D/'assets/cad.js').read_text(encoding='utf-8').strip()[len('window.CAD='):-1])
bom={r['ID']:r for r in csv.DictReader((D/'cad/BOM.csv').open(encoding='utf-8-sig'))}
parts=set(k for k,p in cad['parts'].items() if p['motion']=='slide')
assert parts==set('T01 G02 G03 N01 N02 P01 F03 F04 F06 F09'.split())
def estimate(payload=20):
    if not (0<=payload<1e3):raise ValueError('mass')
    weights={}
    for k in sorted(parts):
        r=bom[k];n=int(r['数量'])
        assert n==cad['parts'][k]['count']
        if k=='G03':continue
        if k=='G02':w=.40
        elif k=='N01':w=.25
        else:w=float(r['单件几何体积_cm3'])*(.0027 if k in ('T01','P01','N02') else .00785)
        weights[k]=n*w
    total=sum(weights.values())+payload
    return dict(kg=weights,payload=payload,total=total,reserve=30-total)
if __name__=='__main__':
    report=estimate()
    assert 26<report['total']<28 and estimate(25)['reserve']<0
    (D/'cad/mass.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(report)
