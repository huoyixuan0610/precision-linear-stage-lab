"""Read back STEP, intersect nontrivially overlapping AABBs with OCC.
Motion test uses the same solids as STEP with per-part transforms. mm and mm³.
"""
from build_cad import *
import hashlib
for f in (supports,structure,drive,nut,limit):f()
objects=[]
for i,(k,x,y,z) in enumerate(instances):
    shape=parts[k]['shape'].translate((x,y,z))
    objects.append((k+'_'+str(i+1),parts[k]['motion'],shape))
read=cq.importers.importStep(str(OUT/'AX500.step')).val()
solids=read.Solids()
assert len(solids)==len(objects) and all(s.isValid() for s in solids)
def sig(s):
    t=s.Center()
    return [round(v,4) for v in (s.Volume(),t.x,t.y,t.z)]
def ordered(items):return sorted([sig(p) for p in items],key=lambda v:tuple(round(t,2) for t in v))
for a,b in zip(ordered(solids),ordered(s for _,_,s in objects)):
    assert all(abs(x-y)<.003 for x,y in zip(a,b)),(a,b)
print('STEP validated',len(solids),'solids',flush=True)
def bbox(s):
    b=s.BoundingBox()
    return ((b.xmin,b.xmax),(b.ymin,b.ymax),(b.zmin,b.zmax))
def intersects(a,b):
    return all(min(u[1],v[1])-max(u[0],v[0])>1e-5 for u,v in zip(a,b))
def sample(q,theta,first=False):
    rows=[]
    for key,m,s in objects:
        if m=='slide':s=s.translate((q,0,0))
        if m=='spin' and theta:s=s.rotate((0,0,40),(1,0,40),theta)
        rows.append((key,m,s,bbox(s)))
    bad=[];tried=0
    for (a,ma,sa,ba),(b,mb,sb,bb) in itertools.combinations(rows,2):
        if not first and ma==mb:continue
        if not first and theta==0 and 'slide' not in (ma,mb):continue
        if not intersects(ba,bb):continue
        tried+=1
        overlap=sa.intersect(sb).Volume()
        if overlap>1e-4:bad.append([a,b,round(overlap,4)])
    print('q, rotation, exact checks, conflicts',q,theta,tried,bad,flush=True)
    return dict(x=q,angle=theta,checks=tried,conflicts=bad)
traces=[sample(0,0,True)]+[sample(x,(-x*36)%360) for x in [-250,-177.5,-125,-51.25,53.75,125,187.5,250]]
# A failed retrofit. Lowering only the table underside by 4 mm at fixed datum.
n=parts['N01']['shape'];pl=parts['T01']['shape']
clearance=pl.distance(n)
low=pl.translate((0,0,-4)).intersect(n).Volume()
print('flange vs plate, gap and reject volume',clearance,low)
assert abs(clearance-3)<.001 and low>1
assert not any(t['conflicts'] for t in traces)
# No end clipping under continuous travel for the specified box envelopes.
margins=dict(rail_end=390-250-70-77.5/2,plate_BK=72-60,bracket_BK=350-13.5-250-26,
             bracket_BF=350-10-250-30,rail_riser_to_bracket=90-23-34,
             flag_to_pickup=136-134,flange_to_deck=round(clearance,4))
assert min(margins.values())>0 and margins['rail_end']-45<0
assert min(math.dist(p,q)-9.5 for p in fixtureXY for q in nutXY+plateXY)>5
assert abs(parts['F01']['shape'].BoundingBox().zmin+8)<1e-5
foundation=[h for h in holes if h['part']=='B01' and h['nominal_mm']==11]
assert len(foundation)==10 and max(h['x_mm'] for h in foundation)==390
assert all(min(410-h['x_mm'],490+h['x_mm'],150-abs(h['y_mm']))-9>=8 for h in foundation)
summary=dict(sha256=hashlib.sha256((OUT/'AX500.step').read_bytes()).hexdigest(),solids=len(solids),
             prototypes=len(parts),nominal=traces,margins_mm=margins,lower4_overlap_mm3=low,
             shortrail_margin_mm=margins['rail_end']-45)
(D/'cad'/'audit.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print('PASS',margins)
