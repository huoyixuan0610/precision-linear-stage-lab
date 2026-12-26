const path=require('node:path'),A=require('node:assert/strict'),fs=require('node:fs')
const {chromium}=(()=>{try{return require('playwright')}catch{return require(path.join(process.env.TASK_NODE_MODULES||path.resolve(path.dirname(process.execPath),'..','node_modules'),'playwright'))}})()
const root=process.cwd(),file=name=>require('node:url').pathToFileURL(path.join(root,name)).href
async function main(){
 const b=await chromium.launch({channel:'msedge',headless:true,args:['--enable-unsafe-swiftshader']})
 try{
 const p=await b.newPage({viewport:{width:1440,height:960},offline:true,acceptDownloads:true})
 const errors=[]
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 p.on('requestfailed',r=>errors.push(r.url()))
 p.setDefaultTimeout(6400)

 // Capture the page at exact frame times using its own simulation clock.
 // CSS subtitles have no effect on the controller. Offline Edge only.
 const {spawn}=require('node:child_process')
 await p.setViewportSize({width:1440,height:960})
 const movie=spawn(process.env.FFMPEG||'ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','12','-c:v','mjpeg','-i','-','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-preset','veryfast','-crf','17','-movflags','+faststart','-an','media/AX500.mp4'],{stdio:['pipe','inherit','inherit']})
 const done=new Promise((res,rej)=>{movie.on('error',rej);movie.on('close',n=>n?rej(new Error('ffmpeg '+n)):res())})
 const frames=[]
 let count=0,stamp=100
 try{
 await p.goto(file('index.html'))
 await p.waitForTimeout(400)
 await p.evaluate(()=>{
  window.requestAnimationFrame=f=>{window.demoTick=f;return 101}
  window.cancelAnimationFrame=()=>window.demoTick=null
  const el=document.createElement('div')
  el.id='subtitle';el.style='position:fixed;inset:auto 0 0 0;display:flex;z-index:99;align-items:center;padding:0 48px;height:88px;font-size:23px;color:white;background:#102d43;border-top:4px solid #35b4a9'
  document.body.appendChild(el)
 })
 const say=async (k,note)=>{
  await p.evaluate(([k,note])=>{document.getElementById('subtitle').innerHTML='<b style="color:#78e4ce;font-size:18px;margin-right:30px">'+k+'</b>'+note},[k,note])
  frames.push([+(count/12).toFixed(2),k,note])
 }
 const snap=async n=>{
   const buf=await p.screenshot({type:'jpeg',quality:91,timeout:14000})
   for(let i=0;i<n;i++){
    if(!movie.stdin.write(buf))await new Promise(res=>movie.stdin.once('drain',res))
    count++
   }
 }
 const click=sel=>p.evaluate(s=>document.querySelector(s).click(),sel)
 const show=async(v,k,note,seconds=4)=>{await click('[data-view='+v+']');await say(k,note);await snap(12*seconds)}
 const loop=async(btn,ticks)=>{
  await click(btn)
  for(let i=0;i<=ticks;i++){
    await p.evaluate(t=>{const f=window.demoTick;window.demoTick=null;if(f)f(t)},stamp+5201*i/ticks)
    await snap(1)
  }
  stamp+=6000
  A.equal(await p.locator('#order').isDisabled(),false)
 }
 await show('iso','01　基准装配','500 mm 水平行程。图中 125 个实体与 STEP 共用同一套几何。')
 await show('explode','02　拆开看','从底板、垫梁、导轨，到四个滑块和台板，沿安装顺序辨认部件。')
 await show('motor','03　传动端','400 W 伺服通过 14 / 12 mm 联轴器，驱动固定端支承的丝杠。')
 await show('nut','04　受力路径','丝杠旋转，螺母座带动台板。螺母法兰到台板下表面只有 3 mm。')
 await show('inside','05　去台板','两轨四滑块承载。注意中间的螺母座与两侧滑块同步移动。',3)
 await say('06　往返演示','理想循环 5.2 秒，负端预置。导程 10 mm，匀速段每分钟 1,500 转。')
 await loop('#run',62)
 await click('#home');await click('[data-panel=inspect]');await click('[data-fit="1"]')
 await say('07　装配复核','24 μm 虽低于 25 μm 限值，加上测量不确定度后仍须复测。');await snap(48)
 await click('[data-panel=work]');await click('[data-view=iso]')
 await say('08　工单 A','正向终点 +50 μm。测两个方向，看差值还是共同斜率更显著。')
 await loop('#measure',31);await snap(24)
 await click('#preload');await say('09　误修','调整换向间隙后仍超差。正反两条线接近，误差随距离一起增长。');await snap(48)
 await click('#cool');await say('10　稳温后','峰值降至 20 μm。初筛通过后，仍要完成三次独立的模拟往返。');await snap(42)
 await say('11　复验 · 加速回放','每次到正端再回负端，检查 11 个位置的双向读数。')
 for(let j=0;j<3;j++)await loop('#verify',23)
 await click('#close')
 A.match(await p.locator('#passes').innerText(),/已关闭/)
 await say('12　关单','三次复验合格，手动关单。切换工单前，先将需要的记录导出。');await snap(42)
 await p.evaluate(()=>{const a=document.getElementById('order');a.value='B';a.dispatchEvent(new Event('change'))})
 await say('13　工单 B','同样 +50 μm，但正反曲线差 64 μm。先排查换向方向相关的问题。')
 await loop('#measure',28);await snap(48)
 await click('#home')
 await p.evaluate(()=>{document.getElementById('design').scrollIntoView();document.querySelectorAll('#choices button')[5].click()})
 await say('14　拒绝反例','阻力增至 1,200 N，等效转矩超过额定值。教学算例不代表实机验证。');await snap(60)
 }finally{movie.stdin.end()}
 await done
 fs.writeFileSync('media/timeline.json',JSON.stringify(frames,null,2))
 console.log(count+' frames, '+count/12+' s')
 A.deepEqual(errors,[])
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
