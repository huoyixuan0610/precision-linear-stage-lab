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

 const test=async (v,msg)=>A.ok(await v,msg)
 const el=s=>p.locator(s)
 const click=async s=>el(s).click()
 const text=s=>el(s).innerText()
 const screen=async name=>{if(process.env.AX_CAPTURE==='1')await p.screenshot({path:'media/'+name+'.png'})}
 const fit=async()=>A.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 const view=async s=>{await click('[data-view='+s+']');await p.waitForTimeout(240)}
 const requests=[]
 p.on('request',r=>{if(!r.url().startsWith('file:'))requests.push(r.url())})
 await p.goto(file('index.html'));await p.waitForTimeout(400)
 A.equal(await el('#part option').count(),34);A.equal(await el('#host canvas').count(),1)
 await screen('station')
 for(const s of ['inside','motor','nut','rail','top','side','explode']){
  await view(s);await screen(s)
 }
 await view('iso');await click('#plus');await click('#minus');await click('#tags')
 const rect=await el('canvas').boundingBox()
 await p.mouse.click(rect.x+.55*rect.width,rect.y+.43*rect.height)
 console.log('ray pick',await el('#part').inputValue())
 await p.mouse.move(rect.x+130,rect.y+100);await p.mouse.down()
 await p.mouse.move(rect.x+220,rect.y+126,{steps:4});await p.mouse.up()
 await click('#tags');await view('iso')
 await el('#travel').focus();await p.keyboard.press('End');A.match(await text('#margin'),/31.25/)
 await p.keyboard.press('Home');A.match(await text('#pos'),/-250/)
 await click('#run');await p.waitForTimeout(570);await click('#pause')
 const a=await text('#pos');await p.waitForTimeout(200);A.equal(await text('#pos'),a)
 await click('#pause');await p.waitForTimeout(300);A.notEqual(await text('#pos'),a)
 await click('#home');A.equal(await text('#pos'),'0.00')
 await click('[data-panel=inspect]')
 for(const [j,r] of ['范围内','待复测','超界'].entries()){await click('[data-fit="'+j+'"]');A.match(await text('#decision'),new RegExp(r))}
 await click('#badrail');A.match(await text('#railresult'),/-13.75/);await screen('inspect')
 await click('.tabs [data-panel=work]')
 const lap=async s=>{
  await click('#'+s)
  A.ok(await el('#order').isDisabled())
  await p.waitForFunction(()=>!document.getElementById('order').disabled,null,{timeout:13500})
  A.equal(await text('#pos'),'-250.00')
 }
 for(const id of ['A','B']){
  await el('#order').selectOption(id)
  A.ok(await el('#close').isDisabled());await lap('measure')
  A.match(await text('#scores'),/50.00/);await screen('job-'+id)
  const first=id==='A'?'#preload':'#cool',second=id==='A'?'#cool':'#preload'
  await click(first);A.match(await text('#notice'),/仍超界/);A.ok(await el('#verify').isDisabled())
  await click(second);A.ok(await el('#verify').isEnabled())
  await click('#verify');await p.waitForTimeout(320);await click('#home');A.match(await text('#passes'),/0 /)
  for(let i=1;i<=3;i++){await lap('verify');A.match(await text('#passes'),new RegExp(i+' / 3'))}
  await click('#close');A.match(await text('#passes'),/已关闭/);await screen('solved')
  const download=p.waitForEvent('download');await click('#save')
  const fileD=await download
  const lines=fs.readFileSync(await fileD.path(),'utf8').trim().split(/\r?\n/)
  A.equal(lines.length,67);A.match(lines.at(-1),/true,closed/)
  if(process.env.AX_CAPTURE)await fileD.saveAs('checks/example-'+id+'.csv')
  console.log(id,'full measurement, wrong and correct fix, aborted run, three cycles, CSV',lines.length-1)
 }
 for(let i=0;i<8;i++){await el('#choices button').nth(i).click();A.match(await text('#result'),i>=4?/拒绝方案/:/部件初筛通过/)}
 await el('#choices button').nth(5).click()
 await p.evaluate(()=>document.getElementById('design').scrollIntoView());await screen('reject')
 await p.evaluate(()=>window.scrollTo(0,0));await fit()
 await p.setViewportSize({width:390,height:844});await p.waitForTimeout(200)
 for(const tab of ['work','inspect','learn']){
  await click('.tabs [data-panel='+tab+']');await fit()
 }
 await p.evaluate(()=>scrollTo(0,0));await screen('mobile')
 await p.goto(file('index.html')+'?flat');await fit()
 A.ok(await el('#host svg').isVisible());await el('#travel').focus();await p.keyboard.press('End')
 A.match(await el('#deck2').getAttribute('transform'),/250/)
 A.deepEqual(requests,[])
 console.log('PASS 8 views, feedback and controls, 8 calculations, mobile, offline 2D')
 A.deepEqual(errors,[])
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
