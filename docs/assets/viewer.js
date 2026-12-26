// Geometry originates in the exact assembly export. Z is up, X is travel.
function createViewer(host,pick){
 const stage=document.getElementById('viewport')
 const canvas=document.createElement('canvas')
 const gl=location.search.includes('flat')?null:(canvas.getContext('webgl2',{alpha:true,antialias:true,preserveDrawingBuffer:true})||canvas.getContext('webgl',{alpha:true,antialias:true,preserveDrawingBuffer:true}))
 if(!gl||!window.THREE){
  stage.classList.add('flat')
  return flatView(host)
 }
 host.appendChild(canvas)
 const T=THREE,ren=new T.WebGLRenderer({canvas,context:gl,antialias:true,alpha:true})
 ren.setPixelRatio(Math.min(1.6,devicePixelRatio||1))
 const scene=new T.Scene(),cam=new T.OrthographicCamera(-600,600,500,-500,1,6000)
 cam.up.set(0,0,1)
 scene.add(new T.HemisphereLight(0xf4fbff,0xb4c5d5,1.53))
 for(const [x,y,z,p] of [[-450,-550,950,2.1],[200,900,500,.95],[600,-120,450,.42]]){
  const light=new T.DirectionalLight(0xffffff,p);light.position.set(x,y,z);scene.add(light)
 }
 const grid=new T.GridHelper(2800,56,0xa1bdc6,0xb1c7d1)
 grid.rotation.x=Math.PI/2;grid.position.z=-27
 grid.material.transparent=true;grid.material.opacity=.32;scene.add(grid)
 const cameraPos=new T.Vector3(),target=new T.Vector3(),ray=new T.Raycaster()
 const cache={},objects=[],picks=[]
 function decoded(s,type){const a=atob(s),b=new Uint8Array(a.length);for(let i=0;i<a.length;i++)b[i]=a.charCodeAt(i);return new type(b.buffer)}
 for(const [key,r] of Object.entries(CAD.parts)){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.BufferAttribute(decoded(r.v,Float32Array),3));g.setIndex(new T.BufferAttribute(decoded(r.f,Uint32Array),1))
  g.computeVertexNormals();g.computeBoundingSphere()
  const mat=new T.MeshStandardMaterial({color:'#'+r.color,roughness:.62,metalness:.25,side:T.DoubleSide})
  cache[key]={g,mat,edge:new T.EdgesGeometry(g,29)}
 }
 const line=new T.LineBasicMaterial({color:0x1d384d,transparent:true,opacity:.34})
 for(const [k,x,y,z] of CAD.instances){
  const r=CAD.parts[k],{g,mat,edge}=cache[k],base=new T.Group(),obj=new T.Mesh(g,mat)
  obj.userData.k=k;obj.add(new T.LineSegments(edge,line));picks.push(obj)
  if(r.motion==='spin')obj.position.z=-40
  base.add(obj);scene.add(base)
  objects.push({base,obj,r,k,x,y,z})
  if(k==='D01'){
   const points=[]
   for(let i=0;i<=2696;i++){
    let a=i*Math.PI/20
    points.push(new T.Vector3(-334+i/4,10.15*Math.cos(a),40+10.15*Math.sin(a)))
   }
   obj.add(new T.Line(new T.BufferGeometry().setFromPoints(points),new T.LineBasicMaterial({color:0x374c5c})))
  }
 }
 // The reference helix moves left/right 10 mm per revolution; no thread contact is solved.
 let az=-.46,alt=.61,zoom=1,mode='iso',offset=0,open=false,active='',hideTable=false,labels=true
 let W=0,H=0,X=0,angle=0,dirty=true,lastTick=0
 const tags=[
 ['M02','伺服',-523,0,81,0,-28],['D02','联轴器',-432,0,46,5,51],
 ['D01','丝杠',-224,0,40,-8,-44],['G01','导轨',183,-90,56,0,44],
 ['T01','工作台',0,0,99,16,-38],['S02','支承端',350,0,61,20,-38],
 ['N02','螺母座',0,0,72,5,-46]
 ].map(([k,text,x,y,z,dx,dy])=>{
  const el=document.createElement('button');el.className='pin';el.textContent=text;el.onclick=()=>pick(k)
  host.appendChild(el);return {el,k,x,y,z,dx,dy}
 })
 function draw(){
  if(!dirty||!W||!H)return
  dirty=false
  const exp=open?1:0
  const span=Math.max(1150, (open?730:630)*W/H)/zoom
  const half=span*H/W/2
  const mid=mode==='motor'?-406:mode==='nut'?X:mode==='rail'?X+60:-76
  const y0=mode==='rail'?-88:0
  target.set(mid+offset,y0,open?66:36)
  cameraPos.set(Math.sin(az)*Math.cos(alt),-Math.cos(az)*Math.cos(alt),Math.sin(alt))
  cam.position.copy(cameraPos.multiplyScalar(2300).add(target))
  cam.left=-span/2;cam.right=span/2;cam.bottom=-half;cam.top=half;cam.lookAt(target);cam.updateProjectionMatrix();cam.updateMatrixWorld()
  grid.visible=!open&&alt>0
  for(const {base,obj,r,k,x,y,z} of objects){
   base.visible=!(hideTable&&['T01','F03','F04','P01','F09'].includes(k))
   const spin=r.motion==='spin'
   base.position.set(x+r.exp[0]*exp+(r.motion==='slide'?X:0),y+r.exp[1]*exp,z+r.exp[2]*exp+(spin?40:0))
   if(spin)base.rotation.x=angle
  }
  for(const [k,c] of Object.entries(cache))c.mat.emissive.setHex(active===k?0x964311:0)
  const used=[]
  for(const t of tags){
    const {el,k}=t,r=CAD.parts[k]
    const q=new T.Vector3(t.x+r.exp[0]*exp+(r.motion==='slide'?X:0),t.y,t.z+r.exp[2]*exp).project(cam)
    const u=(1+q.x)*W/2+t.dx,v=(1-q.y)*H/2+t.dy
    const show=labels&&W>420&&u>33&&u<W-32&&v>36&&v<H-36&&(!hideTable||k!=='T01')&&(hideTable||open||k!=='N02')&&!used.some(a=>Math.abs(a[0]-u)<74&&Math.abs(a[1]-v)<32)
    el.hidden=!show
    if(show){el.style.left=u+'px';el.style.top=v+'px';used.push([u,v])}
  }
  ren.render(scene,cam)
 }
 function resize(){W=host.clientWidth;H=host.clientHeight;ren.setSize(W,H,false);dirty=true;draw()}
 new ResizeObserver(resize).observe(host)
 let drag
 canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY,az,alt];canvas.setPointerCapture(e.pointerId)}
 canvas.onpointermove=e=>{
  if(!drag)return
  const dx=e.clientX-drag[0],dy=e.clientY-drag[1]
  if(dx*dx+dy*dy>9){az=drag[2]-dx*.009;alt=Math.min(1.56,Math.max(-1.48,drag[3]+dy*.009));dirty=true;draw()}
 }
 canvas.onpointercancel=()=>drag=null
 canvas.onpointerup=e=>{
  if(drag&&Math.hypot(e.clientX-drag[0],e.clientY-drag[1])<4){
   const b=canvas.getBoundingClientRect()
   ray.setFromCamera({x:2*(e.clientX-b.x)/W-1,y:1-2*(e.clientY-b.y)/H},cam)
   const hit=ray.intersectObjects(picks.filter(o=>o.parent.visible),false)[0]
   if(hit)pick(hit.object.userData.k)
  }
  drag=null
 }
 canvas.onwheel=e=>{e.preventDefault();scale(Math.exp(-.001*e.deltaY))}
 function scale(n){zoom=Math.max(.55,Math.min(6,zoom*n));dirty=true;draw()}
 function view(v){
  mode=v;az=-.46;alt=.61;zoom=1;offset=0
  open=v==='explode';hideTable=['inside','nut','rail'].includes(v)
  if(v==='top'){az=0;alt=1.5707}
  if(v==='side'){az=0;alt=.03;hideTable=true}
  if(v==='motor'){az=-.12;alt=.45;zoom=3.1}
  if(v==='nut'){az=-.94;alt=.52;zoom=3.6}
  if(v==='rail'){az=.45;alt=.55;zoom=4}
  if(open){zoom=.84;az=-.37;alt=.48}
  dirty=true;draw()
 }
 resize()
 return {flat:false,view,scale,move(x,theta){if(X!==x||angle!==theta){X=x;angle=theta;dirty=true;draw()}},
  select(k){active=k;dirty=true;draw()},tags(){labels=!labels;dirty=true;draw();return labels}}
}
function flatView(host){
 host.innerHTML='<svg viewBox="-600 -220 1050 440" aria-label="行程平面后备图"><rect x="-490" y="-150" width="900" height="300" fill="#92aabc"/><path d="M-390 -90H390M-390 90H390" stroke="#eee" stroke-width="20"/><path d="M-433 0H370" stroke="#435365" stroke-width="20"/><rect x="-564" y="-30" width="100" height="60" fill="#20364c"/><g id="deck2"><rect x="-120" y="-130" width="240" height="260" fill="#e5f2f1" fill-opacity=".72" stroke="#017b75" stroke-width="4"/><path d="M-70 -90H70M-70 90H70" stroke="#058781" stroke-width="38" stroke-dasharray="28 84 28"/></g><text x="-550" y="203" font-size="24" fill="#2b4962">二维行程 · X = −250 … +250 mm</text></svg>'
 const el=document.getElementById('deck2')
 return {flat:true,view(){},scale(){},move(x){el.setAttribute('transform','translate('+x+' 0)')},select(){},tags(){return false}}
}
