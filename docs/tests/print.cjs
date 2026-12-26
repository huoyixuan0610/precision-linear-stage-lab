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

 await p.goto(file('manual/guide.html'));await p.emulateMedia({media:'print'})
 await p.evaluate(()=>document.fonts.ready)
 const check=await p.evaluate(()=>[...document.querySelectorAll('section')].map(s=>{
  const bottom=k=>s.querySelector(k).getBoundingClientRect().bottom
  const gap=s.querySelector('footer').getBoundingClientRect().top-Math.max(bottom('aside'),bottom('article'))
  return [s.querySelector('img').naturalWidth,Math.floor(gap)]
 }))
 console.log('Page clearance px',check.map(r=>r[1]))
 A.ok(check.length===16&&check.every(r=>r[0]>0&&r[1]>5))
 await p.pdf({path:'manual/AX500.pdf',printBackground:true,preferCSSPageSize:true})
 await p.emulateMedia({media:'screen'})
 await p.goto(file('manual/engineering.html'))
 A.equal(await p.locator('section').count(),5)
 A.ok(await p.locator('table').count()>7)
 console.log('HTML',await p.locator('table').count(),'tables')
 A.deepEqual(errors,[])
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
