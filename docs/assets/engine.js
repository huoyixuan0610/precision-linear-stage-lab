/* Pure, deterministic teaching model. mm, seconds, N m; errors in micrometres. */
(function(root){
'use strict'
function motion(t,p){
 if(!p||p.id!=='20-400'||p.pass!==true||p.lead_mm!==10||p.rpm!==1500||p.stroke_s!==2.1||p.cycle_s!==5.2||p.ramp_mm!==12.5||p.accel_s!==.1||p.cruise_s!==1.9||![p.accel_nm,p.cruise_nm,p.decel_nm].every(Number.isFinite))throw RangeError('only rated AX500 motion')
 if(!Number.isFinite(t)||t<0||t>p.cycle_s+1e-9)throw RangeError('cycle time')
 const half=p.cycle_s/2,sign=t<half?1:-1,u=Number((t<half?t:t-half).toFixed(12))
 const a=2500,v=250,h=p.accel_s,c=p.cruise_s
 let d=500,speed=0,torque=0,stage='停留'
 if(u<h){d=.5*a*u*u;speed=a*u;torque=p.accel_nm;stage='加速'}
 else if(u<h+c){d=p.ramp_mm+v*(u-h);speed=v;torque=p.cruise_nm;stage='匀速'}
 else if(u<p.stroke_s){let tail=p.stroke_s-u;d=500-.5*a*tail*tail;speed=a*tail;torque=p.decel_nm;stage='减速'}
 const x=(d-250)*sign
 return {x,v:sign*speed,rpm:sign*speed*60/p.lead_mm,theta:-x*2*Math.PI/p.lead_mm,torque:torque*sign,stage:(sign>0?'去程 · ':'回程 · ')+stage}
}
function scan(temp,rev,round=0){
 if(![temp,rev].every(a=>Number.isFinite(a)&&a>=0&&a<=100)||!Number.isInteger(round)||round<0||round>3)throw RangeError('scan')
 const nodes=Array.from({length:11},(_,i)=>{
  const x=50*i,j=round?0.4*Math.sin((i+1)*round):0
  const e=12e-3*x*temp+j
  return {x,f:e+rev/2,b:e-rev/2}
 })
 const peak=Math.max(...nodes.flatMap(r=>[Math.abs(r.f),Math.abs(r.b)]))
 const spread=Math.max(...nodes.map(r=>Math.abs(r.f-r.b)))
 const pass=peak+2<=25+1e-9 && spread+4<=10+1e-9
 return {nodes,peak,spread,pass,temp,rev,round}
}
function fit(p,s,u=3){
 if(![p,s,u].every(n=>Number.isFinite(n)&&n>=0))throw RangeError('alignment')
 return (p-u>25+1e-9||s-u>46.8+1e-9)?'超界':(p+u<=25+1e-9&&s+u<=46.8+1e-9)?'范围内':'待复测'
}
class Order{
 constructor(which){
  if(!['A','B'].includes(which))throw RangeError('order')
  this.name=which;this.temp=which==='A'?8:3;this.rev=which==='A'?4:64
  this.mode='new';this.n=0;this.events=[];this.records=[];this.log('领取工单 '+which+'，正向终点偏差 +50 μm')
 }
 log(text){this.events.push(text);return text}
 sample(action,run){
  const m=scan(this.temp,this.rev,run)
  this.records.push({...m,action});this.last=m
  return m
 }
 measure(){
  if(this.mode!=='new')return this.log('已测量，按工单继续')
  this.sample('初检',0);this.mode='measured'
  return this.log('双向测量完成。先看斜率和方向差，再选择措施。')
 }
 fix(k){
  if(!['cool','preload'].includes(k))throw RangeError('action')
  if(this.mode!=='measured')return this.log('必须先测量。复验期间不得换件。')
  if(k==='cool')this.temp=3;else this.rev=4
  const action=k==='cool'?'稳定温度':'调整换向间隙'
  const r=this.sample(action,0)
  this.n=0
  if(r.pass){this.mode='verify';return this.log(action+'后初筛通过。再做三次往返测量。')}
  return this.log(action+'后仍超界。对照方向差和两条曲线的中线，再判断。')
 }
 verify(){
  if(this.mode!=='verify')return this.log('尚不具备复验条件')
  const m=this.sample('复验 '+(this.n+1),this.n+1)
  if(!m.pass){this.n=0;this.mode='measured';return this.log('复验超界，计数清零')}
  ++this.n
  if(this.n===3)this.mode='ready'
  return this.log('第 '+this.n+' 次通过，峰值 '+m.peak.toFixed(2)+' μm。'+(this.n===3?'可确认关闭。':''))
 }
 close(){
  if(this.mode!=='ready'||this.n!==3)return this.log('未完成三次合格复验，不能关闭')
  this.mode='closed';return this.log('模拟工单已关闭。可导出本轮记录。')
 }
 csv(){
  let out=['order,step,action,position_mm,forward_um,reverse_um,deltaT_K,reversal_um,pass,state_at_export']
  this.records.forEach((s,i)=>s.nodes.forEach(r=>out.push([this.name,i+1,s.action,r.x,r.f.toFixed(4),r.b.toFixed(4),s.temp,s.rev,s.pass,this.mode].join(','))))
  return '\ufeff'+out.join('\r\n')
 }
}
const api={motion,scan,Order,fit}
if(typeof module!=='undefined')module.exports=api;else root.Lab=api
})(globalThis)
