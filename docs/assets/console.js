'use strict'
const $=s=>document.getElementById(s),f=(v,n=2)=>v.toFixed(n)
const spec=SPEC.drive.cases[0],guide=SPEC.guide
let viewer,job,runType='',busy=false,t=0,prev=0,raf,phase=''
function choose(k){
 $('part').value=k
 const d=CAD.parts[k]
 $('details').innerHTML='<span>× '+d.count+'</span><b>'+d.spec+'</b><p>'+d.basis+'</p><small>运动关系　'+({fixed:'固定于机架',spin:'绕 X 轴旋转',slide:'沿 X 轴随台板移动'})[d.motion]+'</small>'
 if(viewer)viewer.select(k)
}
function panel(id){
 for(const i of ['work','learn','inspect'])$(i).hidden=i!==id
 document.querySelectorAll('.tabs button').forEach(b=>b.classList.toggle('on',b.dataset.panel===id))
}
function view(s){
 viewer.view(s)
 document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('on',s===b.dataset.view))
 if(['motor','nut','rail'].includes(s))choose(({motor:'D02',nut:'N02',rail:'G02'})[s])
}
for(const [k,r] of Object.entries(CAD.parts))$('part').add(new Option(k+'　'+r.name,k))
$('part').onchange=()=>choose($('part').value)
document.querySelectorAll('[data-panel]').forEach(b=>b.onclick=()=>panel(b.dataset.panel))
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view))
document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>{view(b.dataset.go);panel('learn');$('views').scrollIntoView({block:'nearest'})})
viewer=createViewer($('host'),k=>{panel('learn');choose(k)})
if(viewer.flat){
 $('views').textContent='二维后备视图　·　三维旋转需要 WebGL'
 document.querySelectorAll('[data-go]').forEach(b=>b.disabled=true)
}
$('plus').onclick=()=>viewer.scale(1.22);$('minus').onclick=()=>viewer.scale(1/1.22)
$('tags').onclick=()=>$('tags').textContent=viewer.tags()?'标注':'恢复标注'
choose('D01')
function display(p){
 viewer.move(p.x,p.theta)
 $('travel').value=p.x
 $('margin').textContent=f(281.25-Math.abs(p.x))+' mm'
 $('pos').textContent=f(p.x);$('vel').textContent=f(p.v,1);$('rpm').textContent=f(p.rpm,0);$('torque').textContent=f(p.torque,3)
 $('status').textContent=p.stage
}
function place(x){
 if(!Number.isFinite(x)||Math.abs(x)>250)throw RangeError('outside axis')
 display({x,v:0,rpm:0,torque:0,theta:-x*2*Math.PI/spec.lead_mm,stage:x===0?'中位 · 就绪':'静态定位'})
 $('clock').textContent='静态定位'
}
function drawJob(){
 const r=job.last
 $('notice').textContent=job.events.at(-1)
 $('events').innerHTML=job.events.map(t=>'<li>'+t+'</li>').join('')
 $('passes').textContent=job.mode==='closed'?'已关闭':'复验 '+job.n+' / 3'
 $('scores').textContent=r?'峰值 '+f(r.peak)+' μm　方向差 '+f(r.spread)+' μm':'初检　正向 +50 μm，反向待读取'
 const X=x=>36+x*.590,Y=y=>108-y*1.55
 let svg=''
 for(let y=-20;y<=60;y+=20)svg+='<path d="M35 '+Y(y)+'H333" stroke="'+(y?'#d7e2e7':'#90a8b4')+'"/><text x="27" text-anchor="end" y="'+(Y(y)+4)+'">'+y+'</text>'
 for(let x=0;x<=500;x+=100)svg+='<text x="'+X(x)+'" y="138" text-anchor="middle">'+x+'</text>'
 if(!r)svg+='<circle cx="'+X(500)+'" cy="'+Y(50)+'" r="4" fill="#007a70"/><text x="175" y="75" text-anchor="middle">先比较沿程斜率和正反向差值</text>'
 else for(const [k,c] of [['f','#007a70'],['b','#c96127']]){
  svg+='<polyline points="'+r.nodes.map(q=>X(q.x)+','+Y(q[k])).join(' ')+'" stroke="'+c+'" fill="none" stroke-width="2"/>'
  for(const q of r.nodes)svg+='<g transform="translate('+X(q.x)+' '+Y(q[k])+')" fill="'+c+'">'+(k==='f'?'<circle r="3"/>':'<path d="M0 -4L4 0 0 4 -4 0Z"/>')+'<title>'+q.x+' mm / '+f(q[k])+' μm</title></g>'
 }
 $('chart').innerHTML=svg
 for(const [button,mode] of Object.entries({measure:'new',cool:'measured',preload:'measured',verify:'verify',close:'ready'}))$(button).disabled=busy||!!runType||job.mode!==mode
 $('save').disabled=!r
 $('reset').disabled=$('order').disabled=!!runType
}
function reset(){
 if(runType)return
 job=new Lab.Order($('order').value);drawJob()
}
function controls(){
 $('pause').disabled=!runType
 $('pause').textContent=busy?'暂停':runType?'继续':'暂停'
 $('run').disabled=!!runType
 $('travel').disabled=!!runType
 $('home').textContent=runType?'中止并回中':'回中'
 drawJob()
}
function paint(){
 const m=Lab.motion(t,spec);phase=m.stage;display(m)
 $('clock').textContent=f(t)+' / 5.20 s'
}
function tick(now){
 if(!busy)return
 if(prev)t=Math.min(spec.cycle_s,t+(now-prev)*.001*Number($('rate').value))
 prev=now;paint()
 if(t>=spec.cycle_s){
  busy=false
  if(runType==='verify')job.verify()
  if(runType==='measure')job.measure()
  $('status').textContent='完成 · 负端停留'
  runType='';controls();return
 }
 raf=requestAnimationFrame(tick)
}
function start(kind){
 if(runType)return
 if(kind==='verify'&&job.mode!=='verify'||kind==='measure'&&job.mode!=='new')return
 runType=kind;busy=true;t=prev=0;controls();paint()
 if(kind!=='cycle')$('notice').textContent='正在往返，走完整个循环后记录 11 个位置的双向模拟读数。'
 raf=requestAnimationFrame(tick)
}
$('run').onclick=()=>start('cycle')
$('measure').onclick=()=>start('measure')
$('verify').onclick=()=>start('verify')
$('pause').onclick=()=>{
 if(!runType)return
 busy=!busy;prev=0;controls()
 if(busy)raf=requestAnimationFrame(tick)
 else{cancelAnimationFrame(raf);$('status').textContent='画面暂停 · 读数冻结'}
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&busy)$('pause').click()})
$('travel').oninput=e=>{if(!runType)place(+e.target.value)}
$('home').onclick=()=>{
 cancelAnimationFrame(raf)
 if(runType==='verify'||runType==='measure')job.log('本次中止，未计入测量或复验。')
 busy=false;t=prev=0;runType='';controls();place(0)
}
$('order').onchange=$('reset').onclick=reset
for(const id of ['cool','preload'])$(id).onclick=()=>{job.fix(id);drawJob()}
$('close').onclick=()=>{job.close();drawJob()}
$('save').onclick=()=>{
 const url=URL.createObjectURL(new Blob([job.csv()],{type:'text/csv;charset=utf-8'}))
 const a=document.createElement('a');a.href=url;a.download='AX500-'+job.name+'-'+job.mode+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000)
}
reset();controls();place(0)
function fit(){
 const p=+$('parallel').value,s=+$('height').value,d=Lab.fit(p,s)
 $('pp').textContent=p+' ± 3';$('ss').textContent=s+' ± 3'
 $('decision').textContent=d+'　'+({'范围内':'上下界均在允许范围内。','待复测':'区间跨越边界，不能直接放行。','超界':'至少一项的下界也超出限值。'})[d]
 $('decision').className=d==='范围内'?'':'warn'
}
document.querySelectorAll('[data-fit]').forEach(b=>b.onclick=()=>{
 const r=guide.alignment[+b.dataset.fit]
 $('parallel').value=r.p_um;$('height').value=r.s1_um;fit()
})
$('parallel').oninput=$('height').oninput=fit;fit()
$('badrail').onclick=()=>$('railresult').textContent='端部净距 '+f(guide.short_rail.end_clearance_mm)+' mm，滑块会越过轨端，拒绝这一组合。三维仍显示基准轨。'
const options=[...SPEC.drive.cases,...SPEC.drive.rejects]
function result(i){
 const d=options[i],values=[['工作转速 · rpm',f(d.rpm,0)],['峰值 · N·m',f(d.peak_nm,3)],['等效 · N·m',f(d.rms_nm,3)],['负载惯量比',f(d.inertia_ratio)],['轴向位移 · μm',f(d.elastic_um)],['热伸长 · μm',f(d.thermal_um,1)]]
 $('result').innerHTML='<div class="values">'+values.map(([a,b])=>'<div>'+a+'<b>'+b+'</b></div>').join('')+'</div><p><strong>'+(d.pass?'部件初筛通过':'拒绝方案　'+d.reasons.join('、'))+'</strong>　'+d.screw+'　/　'+d.motor+'　·　转速限值 '+f(d.limit_rpm,0)+' rpm　·　额定转矩 '+d.rated_nm+' N·m　·　建议惯量比 ≤ '+d.ratio_limit+'　·　热伸长单项预算 20 μm</p><p class="caution">'+(i===0?'保留基准方案。联轴器常用转矩 3.5 N·m 低于电机瞬时峰值 3.82 N·m。选用前仍需复核限扭、键槽与实际找正。':i<4?'这里只替换计算参数。备用组合需重选联轴器和安装接口，未生成替代 CAD。':'反例只在计算区运行，不向基准三维机台写入异常参数。')+'</p>'
 document.querySelectorAll('#choices button').forEach((b,j)=>b.classList.toggle('on',i===j))
}
options.forEach((d,i)=>{
 const b=document.createElement('button')
 b.textContent=d.title||'Ø'+d.diameter_mm+' · '+d.power_w+' W';b.onclick=()=>result(i);$('choices').appendChild(b)
})
result(0)
$('trap').textContent='法兰与台板原有 3 mm 间隙。将台板单独下移 4 mm，实体求交得到 '+f(SPEC.audit.lower4_overlap_mm3,1)+' mm³ 重叠。基准装配在九个采样位置没有检出重叠。'
$('force').textContent='同为 30 kg，滑块峰值从居中的 '+f(guide.centered.peak_n)+' N 增至偏心的 '+f(guide.nominal.peak_n)+' N。另用 20 kg 工装做台板有限元分析，右移 45 mm 后，工装区平均下沉从 '+f(SPEC.plate.baseline.centered.fixture_mean_um,3)+' 增至 '+f(SPEC.plate.baseline.eccentric.fixture_mean_um,3)+' μm。'

function entry(){
 const name=location.hash.slice(1)
 if(!['work','inspect','explode'].includes(name))return
 if(name==='explode'){panel('learn');view(name)}else panel(name)
 document.getElementById('station').scrollIntoView({block:'start'})
}
window.addEventListener('hashchange',entry)
entry()
