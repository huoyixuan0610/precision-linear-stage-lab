// Run offline with node tests/engine.cjs. Read-only, no browser, no scheduler.
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const A = require('node:assert/strict')
const crypto = require('node:crypto')
const {motion, scan, fit, Order} = require('../assets/engine.js')
const file = name => path.join(__dirname, '..', name)
const read = name => fs.readFileSync(file(name), 'utf8').replace(/^\uFEFF/, '')
const json = name => JSON.parse(read(name))
const drive = json('selection.json'), guide = json('guide.json'), audit = json('cad/audit.json')
const p = drive.cases[0], design = drive.design, g = guide.geometry, cat = guide.catalog
function decode(name, key) {
  const raw = read(name).trim(), prefix = 'window.' + key + '='
  A.ok(raw.startsWith(prefix) && raw.endsWith(';'), name)
  return JSON.parse(raw.slice(prefix.length, -1))  // never execute bundled data
}
const cad = decode('assets/cad.js', 'CAD')
const embedded = decode('assets/data.js', 'SPEC')
const near = (a,b,tol=1e-8) => A.ok(Number.isFinite(a) && Number.isFinite(b) && Math.abs(a-b)<=tol,
                                    String(a)+' vs '+String(b)+' (tolerance '+tol+')')
const sum = a => a.reduce((s,n)=>s+n,0)
const coords = id => cad.instances.filter(x=>x[0]===id).map(i=>i.slice(1))
const sorted = a => a.map(x=>x.join(',')).sort()
function meshLimits(id,axis) {
  const bytes = Buffer.from(cad.parts[id].v, 'base64')
  A.equal(bytes.length%12,0)
  let lo=Infinity, hi=-Infinity
  for(let i=4*axis;i<bytes.length;i+=12) {
    const v=bytes.readFloatLE(i)
    lo=Math.min(lo,v)
    hi=Math.max(hi,v)
  }
  A.ok(Number.isFinite(lo) && Number.isFinite(hi) && lo<hi)
  return [lo,hi]
}
let passed = 0
function test(name, f) {
  try { f(); console.log('PASS '+name); passed++ }
  catch(e) { console.error('FAIL '+name); throw e }
}

test('offline numerical tables and STEP fingerprint',()=>{
  A.deepEqual(embedded.drive, drive)
  A.deepEqual(embedded.guide, guide)
  A.deepEqual(embedded.audit, audit)
  const bytes = fs.readFileSync(file('cad/AX500.step'))
  A.equal(crypto.createHash('sha256').update(bytes).digest('hex'),audit.sha256)
  A.equal(audit.solids, cad.instances.length)
  A.equal(audit.prototypes, Object.keys(cad.parts).length)
  A.equal(audit.solids,125)
  A.equal(audit.prototypes,34)
  for(const [id,part] of Object.entries(cad.parts)) {
    A.equal(coords(id).length,part.count,id)
    A.ok(coords(id).flat().every(Number.isFinite))
  }
  A.ok(cad.parts.D01.spec.includes(p.screw))
  A.ok(cad.parts.M02.spec.includes(p.motor))
  A.ok(cad.parts.D02.spec.includes(p.coupling))
  for(const id of ['D01','D02','M04']) A.equal(cad.parts[id].motion,'spin')
  for(const id of ['N01','N02','G02','G03','T01','P01']) A.equal(cad.parts[id].motion,'slide')
  for(const id of ['G01','B01','S01','S02','M02','P02']) A.equal(cad.parts[id].motion,'fixed')
})

test('CAD loop and short-rail / lowered-deck negative controls',()=>{
  const [x0,x1] = meshLimits('D01',0)
  near(x1-x0,design.shaft_mm)
  const fixed = coords('S01')[0][0], supported = coords('S02')[0][0]
  near(supported-fixed,design.span_mm)
  near(design.stroke_mm/2-fixed,design.compression_mm)
  near(design.stroke_mm,g.stroke_mm)
  const [l,r]=meshLimits('G01',0)
  near(r-l,g.rail_length_mm)
  near(meshLimits('G01',2)[0],g.rail_z_mm)
  near(meshLimits('T01',2)[0],g.table_z_mm)
  near(meshLimits('G02',2)[1],g.table_z_mm)
  near(g.rail_y_mm[1]-g.rail_y_mm[0],design.guide_spacing_mm)
  near(g.block_x_mm[1]-g.block_x_mm[0],design.block_spacing_mm)
  const points=(xs,ys)=>xs.flatMap(x=>ys.map(y=>[x,y]))
  A.deepEqual(sorted(coords('G02').map(pos=>pos.slice(0,2))),sorted(points(g.block_x_mm,g.rail_y_mm)))
  A.deepEqual(sorted(coords('F02').map(pos=>pos.slice(0,2))),sorted(points(g.rail_holes_x_mm,g.rail_y_mm)))
  A.deepEqual(sorted(coords('F03').map(pos=>pos.slice(0,2))),sorted(g.table_holes_xy_mm))
  A.deepEqual(coords('P02').map(a=>a[0]).sort((a,b)=>a-b),[-250,250])
  const edge = Math.max(...coords('G03').map(pos=>Math.abs(pos[0])))+meshLimits('G03',0)[1]
  near(edge,(design.block_spacing_mm+cat.block_length_mm)/2)
  near(r-250-edge,audit.margins_mm.rail_end)
  near(g.end_clearance_mm,audit.margins_mm.rail_end)
  near(guide.short_rail.rail_length_mm/2-250-edge,audit.shortrail_margin_mm)
  near(guide.short_rail.end_clearance_mm,audit.shortrail_margin_mm)
  A.ok(g.fits && !guide.short_rail.fits && audit.shortrail_margin_mm<0)
  A.ok(audit.lower4_overlap_mm3>0 && audit.margins_mm.flange_to_deck<4)
  A.ok(Object.values(audit.margins_mm).every(n=>n>0))
})

test('nine STEP poses map to the same screw phase as the forward stroke',()=>{
  A.equal(audit.nominal.length,9)
  const seen = new Set()
  for(const q of audit.nominal) {
    seen.add(q.x)
    A.deepEqual(q.conflicts,[])
    A.ok(q.checks>0)
    const t = q.x===-250 ? 0 : q.x===250 ? p.stroke_s : p.accel_s+(q.x+250-p.ramp_mm)/250
    const frame = motion(t,p)
    near(frame.x,q.x)
    const rad = q.angle*Math.PI/180
    near(Math.sin(frame.theta),Math.sin(rad))
    near(Math.cos(frame.theta),Math.cos(rad))
  }
  A.ok(seen.has(0) && seen.has(-250) && seen.has(250))
})

test('design gates and injected faults',()=>{
  A.deepEqual(drive.cases.map(c=>c.id),['20-400','20-750','25-400','25-750'])
  A.equal(drive.rejects.length,4)
  for(const c of drive.cases) {
    A.equal(c.pass,true)
    A.deepEqual(c.reasons,[])
    A.ok(c.peak_nm<c.motor_peak_nm && c.rms_nm<c.rated_nm)
    A.ok(c.inertia_ratio<c.ratio_limit && c.rpm<c.limit_rpm)
    A.ok(c.thrust_n<Math.min(c.buckling_n,c.compression_n))
    near(c.thermal_um,design.stroke_mm*12e-3*design.delta_k)
    near(c.elastic_um,c.thrust_n/c.stiffness_n_um)
  }
  A.ok(p.peak_nm < p.coupling_rating_nm && p.motor_peak_nm > p.coupling_rating_nm)
  const [fast,drag,mass,hot] = drive.rejects
  A.ok(fast.rpm>fast.limit_rpm)
  A.ok(drag.peak_nm<drag.motor_peak_nm && drag.rms_nm>drag.rated_nm)
  A.ok(mass.inertia_ratio>mass.ratio_limit)
  A.ok(hot.thermal_um>design.thermal_budget_um)
  for(const r of drive.rejects) {
    A.equal(r.pass,false)
    A.ok(r.reasons.length>0)
  }
  for(const bad of [null, ...drive.cases.slice(1), ...drive.rejects, { ...p, pass:false },
    {...p,pass:'false'}, {...p,pass:1}, {...p,lead_mm:5}, {...p,rpm:2000},
    {...p, lead_mm:0}, {...p,stroke_s:2}, {...p,cycle_s:Infinity},
    {...p,cruise_nm:NaN}, {...p,decel_nm:null}, {...p,accel_nm:'0.5'}]) {
    A.throws(()=>motion(.08,bad),RangeError)
  }
})

test('phase boundaries, 1 ms kinematics, RMS torque, travel and return energy',()=>{
  near(p.cycle_s,2*(p.stroke_s+design.dwell_s))
  near(p.rpm,60*design.speed_mm_s/p.lead_mm)
  near(p.thrust_n,design.mass_kg*design.accel_m_s2+design.resistance_n)
  for(const [t,x,v,torque] of [[0,-250,0,p.accel_nm],[.1,-237.5,250,p.cruise_nm],
    [2,237.5,250,p.decel_nm],[2.1,250,0,0],[2.6,250,0,-p.accel_nm],
    [2.7,237.5,-250,-p.cruise_nm],[4.6,-237.5,-250,-p.decel_nm],
    [4.7,-250,0,0],[5.2,-250,0,0]]) {
    const r = motion(t,p)
    near(r.x,x); near(r.v,v); near(r.torque,torque)
  }
  let distance=0, turns=0, torque2=0, returned=0
  for(let i=0;i<5200;i++) {
    const a=motion(i/1000,p), b=motion((i+1)/1000,p), mid=motion((i+.5)/1000,p)
    near((b.x-a.x)*1000,mid.v)
    near(mid.rpm,mid.v*60/p.lead_mm)
    near((a.theta-b.theta)*1000/(2*Math.PI),mid.rpm/60)
    A.ok(Math.abs(mid.x)<=250 && Math.abs(mid.v)<=250+1e-9)
    A.ok(Math.abs((b.v-a.v))<=design.accel_m_s2+1e-9)
    distance+=Math.abs(b.x-a.x)
    turns+=Math.abs(b.theta-a.theta)/(2*Math.PI)
    torque2+=mid.torque**2
    returned+=Math.max(0,-mid.torque*mid.rpm*Math.PI/30)/1000
  }
  near(distance,1000); near(turns,100)
  near(Math.sqrt(torque2/5200),p.rms_nm); near(returned,2*p.return_per_stop_j)
})

test('force and moment balance in all seven guide phases',()=>{
  const [cx,cy,cz]=guide.nominal.cg_mm
  const m=guide.nominal.mass_kg, W=m*9.80665
  near(m,design.mass_kg)
  const phases=Object.values(guide.nominal.phases)
  A.equal(phases.length,7)
  const pv=[]
  for(const q of phases) {
    near(q.drive_n-q.drag_n,m*q.accel_m_s2)
    near(sum(q.blocks.map(b=>b.rz_n)),W)
    near(sum(q.blocks.map(b=>b.ry_n)),0)
    near(sum(q.blocks.map(b=>b.x_mm*b.rz_n)),W*cx+q.drive_n*(40-cz)-q.drag_n*(57-cz))
    near(sum(q.blocks.map(b=>b.y_mm*b.rz_n)),W*cy)
    near(sum(q.blocks.map(b=>b.x_mm*b.ry_n)),-m*q.accel_m_s2*cy)
    for(const b of q.blocks) {
      near(b.pe_n,Math.abs(b.rz_n)+Math.abs(b.ry_n))
      pv.push(b.pe_n)
    }
  }
  near(Math.max(...pv),guide.nominal.peak_n)
  near(Math.max(...phases.map(q=>Math.abs(q.drive_n))),p.thrust_n)
})

test('uncertainty guard bands, inclusive decimal limits and invalid numbers',()=>{
  const labels={inside:'范围内',review:'待复测',outside:'超界'}
  for(const r of guide.alignment) {
    near(r.p_limit_um,cat.parallelism_um)
    near(r.s1_limit_um,cat.height_at_500_um*design.guide_spacing_mm/500)
    A.equal(fit(r.p_um,r.s1_um,r.uncertainty_um),labels[r.status])
  }
  A.equal(fit(22,43.8,3),'范围内')
  A.equal(fit(28,49.8,3),'待复测')
  A.equal(fit(28.00001,0,3),'超界')
  A.equal(fit(0,49.80001,3),'超界')
  A.ok(scan(2.2,6).pass && scan(3.1,6).pass && scan(3.5,4).pass)
  A.ok(!scan(3.50001,4).pass && !scan(2.2,6.00001).pass)
  for(const x of [-.01,NaN,Infinity,null,'2',true]) {
    A.throws(()=>motion(x,p),RangeError)
    A.throws(()=>scan(x,4),RangeError)
    A.throws(()=>scan(2,x),RangeError)
    A.throws(()=>fit(x,1),RangeError)
    A.throws(()=>fit(1,x),RangeError)
    A.throws(()=>fit(1,1,x),RangeError)
  }
  A.throws(()=>motion(5.20001,p),RangeError)
  A.throws(()=>scan(101,1),RangeError)
  A.throws(()=>scan(2,101),RangeError)
  for(const i of [-1,.2,4,Infinity]) A.throws(()=>scan(1,4,i),RangeError)
  A.throws(()=>new Order('X'),RangeError)
})

test('two distinct signatures share +50 um, longitudinal origin and both directions',()=>{
  const a=scan(8,4), b=scan(3,64)
  for(const s of [a,b]) {
    A.equal(s.nodes.length,11)
    A.equal(s.pass,false)
    near(s.nodes.at(-1).f,50)
    near(s.spread,s.rev)
    for(const [i,r] of s.nodes.entries()) {
      near(r.x,i*50)
      near((r.f+r.b)/2,r.x*12e-3*s.temp)
      near(r.f-r.b,s.rev)
      // Metrology zero at mechanical X=-250; final coordinate at X=+250.
      const t=i===0 ? 0 : i===10 ? 2.1 : .1+(r.x-12.5)/250
      near(motion(t,p).x+250,r.x)
      near(motion(2.6+2.1-t,p).x+250,r.x)
    }
  }
  near(a.nodes.at(-1).b,46)
  near(b.nodes.at(-1).b,-14)
})

// The pure Order API receives a completed-cycle event from the UI. This test
// supplies complete sampled strokes before each event and does not test the UI.
function cycle(o) {
  const positions=[0,1.05,2.1,2.6,3.65,4.7,5.2].map(t=>motion(t,p).x)
  ;[-250,0,250,250,0,-250,-250].forEach((x,i)=>near(positions[i],x))
  o.verify()
}

for(const id of ['A','B']) test('work order '+id+' wrong action, interrupted streak, three retests and CSV',()=>{
  const o=new Order(id), good=id==='A'?'cool':'preload', bad=id==='A'?'preload':'cool'
  o.fix(good); o.verify(); o.close()
  A.equal(o.mode,'new'); A.equal(o.records.length,0)
  A.throws(()=>o.fix('skip'),RangeError)
  o.measure(); o.measure()
  A.equal(o.mode,'measured'); A.equal(o.records.length,1)
  o.fix(bad); o.verify(); o.close()
  A.equal(o.mode,'measured'); A.equal(o.last.pass,false)
  o.fix(good); o.close()
  A.equal(o.mode,'verify'); A.equal(o.last.pass,true)
  const n=o.records.length
  o.fix(bad)
  A.equal(o.records.length,n)
  cycle(o); cycle(o)
  A.equal(o.n,2); o.close(); A.equal(o.mode,'verify')
  // Inject a real recurrence on the third run. No previous pass may survive.
  if(id==='A') o.temp=8
  else o.rev=64
  cycle(o); o.close()
  A.equal(o.n,0); A.equal(o.mode,'measured'); A.equal(o.last.pass,false)
  o.fix(good)
  for(let i=1;i<=3;i++) {
    cycle(o)
    A.equal(o.n,i); A.equal(o.last.round,i); A.equal(o.last.pass,true)
    if(i<3) { o.close(); A.equal(o.mode,'verify') }
  }
  A.equal(o.mode,'ready')
  o.close(); A.equal(o.mode,'closed')
  const csv = o.csv()
  o.verify(); o.measure(); o.fix(bad); o.close()
  A.equal(o.csv(),csv)
  A.ok(csv.startsWith('\uFEFF'))
  const [header,...rows]=csv.slice(1).trimEnd().split(/\r?\n/)
  A.ok(header.endsWith('state_at_export'))
  A.equal(rows.length,o.records.length*11)
  rows.forEach((line,i)=>{
    const j=Math.floor(i/11), record=o.records[j], node=record.nodes[i%11]
    const cols=line.split(',')
    A.deepEqual(cols.slice(0,3),[id,String(j+1),record.action])
    near(+cols[3],node.x); near(+cols[4],node.f,.0000501); near(+cols[5],node.b,.0000501)
    near(+cols[6],record.temp); near(+cols[7],record.rev)
    A.equal(cols[8],String(record.pass)); A.equal(cols[9],'closed')
  })
})
console.log('PASS '+passed+' pure logic / data consistency groups')
