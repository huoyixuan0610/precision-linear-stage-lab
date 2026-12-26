"""AX-500 A3 drawing issue. 4 SVG units per paper mm.
Regenerate with Python 3, Node.js + Playwright and Edge. Input tables from build_cad.py.
Uses a controlled set of simplified projections. Not a general STEP-to-drawing converter.
"""
from pathlib import Path
import csv, math, json, hashlib, subprocess, os, sys, html, base64, struct
from collections import Counter
D=Path(__file__).resolve().parent
C=D/'cad'
def read(name):
    with (C/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
holes=read('holes.csv')
bom={p['ID']:p for p in read('BOM.csv')}
audit=json.loads((C/'audit.json').read_text(encoding='utf-8'))
sig=hashlib.sha256((C/'AX500.step').read_bytes()).hexdigest()
assert audit['sha256']==sig and audit['solids']==sum(int(v['数量']) for v in bom.values())
assert audit['prototypes']==len(bom)
# A tessellation check links the projected key dimensions to the CAD-generated viewer.
# Its 0.07 mm tolerance applies only to the mesh comparison, never to machining.
meshdata=(D/'assets'/'cad.js').read_text(encoding='utf8').strip()
mesh=json.loads(meshdata[meshdata.index('{'):].rstrip(';'))
assert Counter(row[0] for row in mesh['instances'])=={s:int(r['数量']) for s,r in bom.items()}
def check_extent(key,expected):
    pts=struct.iter_unpack('<3f',base64.b64decode(mesh['parts'][key]['v']))
    dims=[j for axis in zip(*pts) for j in (min(axis),max(axis))]
    assert all(abs(a-b)<=.07 for a,b in zip(dims,expected)),(key,dims)
for keyname,dims in {
 'B01':(-490,410,-150,150,-24,0),'B02':(-390,390,-23,23,0,42),
 'T01':(-120,120,-130,130,72,94),'G01':(-390,390,-10,10,42,59.5),
 'G02':(-25.25,25.25,-31.5,31.5,46.6,72),'D01':(-430,370,-10,10,30,50),
 'D02':(-449,-416,-20,20,20,60),'M01':(-465,-399,-43,43,0,69),
 'M02':(-564,-473,-28,28,12,79.5),'M03':(-473,-462,-30,30,10,70),
 'M04':(-462,-435,-7,7,33,47),'N01':(-20,20,-22,22,11,69),
 'N02':(-10,30,-34,34,10,72),'S01':(-13.5,13.5,-35,35,12,60),
 'S02':(-10,10,-35,35,12,60),'P01':(-16,16,-134,-130,32,92),
 'P02':(-17,17,-150,-136,0,46)
}.items():check_extent(keyname,dims)
for group,xx,yy in [('S01',[-350],[0]),('S02',[350],[0]),('G02',[-70,70],[-90,90]),
                    ('G01',[0],[-90,90]),('B02',[0],[-90,90]),('P02',[-250,250],[0])]:
    assert {tuple(r[1:]) for r in mesh['instances'] if r[0]==group}=={(x,y,0) for x in xx for y in yy}
steps={round(v[0],3) for v in struct.iter_unpack('<3f',base64.b64decode(mesh['parts']['D01']['v']))}
assert {-430,-376.5,-336.5,345,355.15,356.3,370}<=steps
print('CAD: 17 body envelopes, 6 placement groups, 7 shaft stations checked')
# Preflight the actual hole map against each dimension group below. Catch stale drawings.
def chain(part,diam,xs,ys):
    expected={(float(x),float(y)) for x in xs for y in ys}
    found=[(float(r['x_mm']),float(r['y_mm'])) for r in holes if r['part']==part and float(r['nominal_mm'])==diam]
    return expected,found
def key(part,d,xs,ys,rest=()):
    a,b=chain(part,d,xs,ys)
    for xx,yy in rest:a|=chain(part,d,xx,yy)[0]
    assert len(b)==len(a) and a==set(b),(part,d,sorted(a^set(b)))
sx=[-330,-270,-150,-30,30,150,270,330]
key('B01',8.6,sx,[-90,90])
key('B01',11,[-420,-200,0,200,390],[-133,133])
assert (410-400-18/2,410-390-18/2)==(1,11)
key('B01',6,[-357.5,-342.5,350],[-27,27],[([-442,-410],[-33,33])])
key('B01',4,[-260,-240,240,260],[-143])
key('B02',5,range(-360,361,60),[0])
key('B02',8,sx,[0])
key('T01',6.6,[-90,-50,50,90],[-116.5,-63.5,63.5,116.5],[([-2,20],[-26,26])])
key('T01',8,[-90,-45,0,45,90],[-42,42])
assert len(holes)==91 and 53.5+40+681.5+25==800 and 12+28==42+30-32==40
assert math.isclose(math.hypot(2,16)-9.5,6.6245154966,abs_tol=1e-8)
N='#153246'; B='#185f89'; G='#007467'; R='#a1481b'; T='#4a6475'; L='#a8bdc7'
M='#e4edf2'; F='#d6e8f5'; E='#cef0e9'; A='#ffead1'; W='#fff'; Z='none'
page=[];out=[]
def put(s):out.append(s)
def line(x,y,u,v,c=N,w=1.5,d=''):
    put(f'<path d="M{x},{y}L{u},{v}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d or "none"}" fill="none"/>')
def rect(x,y,w,h,f=W,c=N,l=1.6,r=0,d=''):
    put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{c}" stroke-width="{l}" stroke-dasharray="{d or "none"}"/>')
def circ(x,y,r,f=W,c=N,w=1.5,d=''):
    put(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d or "none"}"/>')
def poly(points,f,c=N,w=1.4):
    put('<polygon points="'+' '.join(f'{x},{y}' for x,y in points)+f'" fill="{f}" stroke="{c}" stroke-width="{w}"/>')
def txt(x,y,t,s=17,c=N,a='start',b=400,halo=0,rot=0):
    st='paint-order:stroke;stroke:white;stroke-width:5px;stroke-linejoin:round' if halo else ''
    put(f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{a}" font-size="{s}" font-weight="{b}" style="{st}" transform="rotate({rot},{x},{y})">{html.escape(str(t))}</text>')
def label(x,y,t):txt(x,y,t,17,B,'middle',600,1)
def ct(x,y,u,v):line(x,y,u,v,B,1,'17 4 3 4')
def cross(x,y,r):
    ct(x-r,y,x+r,y);ct(x,y-r,x,y+r)
def arrow(x,y,s=1,c=B,vertical=False,k=10):
    a=[(0,0),(k*s,3),(k*s,-3)]
    poly([(x+(dy if vertical else dx),y+(dx if vertical else dy)) for dx,dy in a],c,c,.6)
def dh(x1,x2,ref,y,t):
    x1,x2=sorted([x1,x2])
    for x in [x1,x2]:line(x,ref,x,y+(6 if y>ref else -6),B,1)
    line(x1,y,x2,y,B,1.2)
    arrow(x1,y);arrow(x2,y,-1);label((x1+x2)/2,y-8,t)
def dv(y1,y2,ref,x,t):
    y1,y2=sorted([y1,y2])
    for y in [y1,y2]:line(ref,y,x+(6 if x>ref else -6),y,B,1)
    line(x,y1,x,y2,B,1.2);arrow(x,y1,1,B,True);arrow(x,y2,-1,B,True)
    txt(x-8,(y1+y2)/2,t,17,B,'middle',600,1,-90)
def lead(x,y,u,v,ex,t,c=N):
    circ(x,y,3,c,c)
    line(x,y,u,v,c,1.3);line(u,v,ex,v,c,1.3)
    txt(ex,v-7,t,16,c,'end' if ex>u else 'start',600,1)
def block(x,y,t,detail=''):
    rect(x,y-18,6,20,G,Z)
    txt(x+15,y,t,20,N,'start',700)
    if detail:txt(x+15,y+26,detail,16,T)
def note(x,y,rows,size=17,step=29):
    for i,r in enumerate(rows):
        col=R if r.startswith('!') else T
        txt(x,y+i*step,r.lstrip('!'),size,col)
def grid(x,y,widths,labels,rows,h=40,fs=16):
    wi=sum(widths)
    for j,row in enumerate([labels]+rows):
        yy=y+j*h
        rect(x,yy,wi,h,(N if j==0 else W if j%2 else '#f1f6f8'),Z)
        for i,t in enumerate(row):
            xx=x+sum(widths[:i])
            if i:line(xx,yy,xx,yy+h,('#547083' if j==0 else '#d8e3e8'),1)
            txt(xx+11,yy+h/2+fs*.35,t,fs,W if j==0 else (G if not i else N),'start',650 if j==0 or not i else 400)
    rect(x,y,wi,h*(len(rows)+1),Z,L,1)
def begin(title,desc,code,sc,foot):
    i=len(page)+1
    out.clear()
    put('<section><svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 1680 1188">')
    put(f'<defs><pattern id="h{i}" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="#f2f6f8"/><path d="M0,12L12,0" stroke="#bacbd3" stroke-width="1.3"/></pattern></defs>')
    rect(32,32,1616,1124,W,N,2.2)
    rect(33,33,160,72,N,Z)
    txt(113,80,'AX-500',32,W,'middle',700)
    txt(218,79,title,30,N,'start',700)
    txt(818,76,desc,18,T)
    txt(1615,78,f'{code}   /   {i:02d}',23,G,'end',700)
    line(32,106,1648,106,N,2)
    line(32,1074,1648,1074,N,2)
    for x in (794,1080,1330,1512):line(x,1074,x,1156,N,1.4)
    txt(57,1107,foot,16,N,'start',600)
    txt(57,1136,'评审图  /  当前版不作加工放行依据。未注公差、配合与表面处理待定。',16,R)
    for x,a,b in [(811,'图    号',f'AX500-{code}-{i:02d}'),(1097,'比例 / 单位',sc+'  ·  mm'),(1347,'版次 / 幅面','A   /   A3'),(1530,'图    页',f'{i} / 6')]:
        txt(x,1103,a,15,T);txt(x,1135,b,20,N,'start',650)
    return f'url(#h{i})'
def end():
    put('</svg></section>');page.append(''.join(out))
def symbol(x,y,t,c=G):
    circ(x,y,14,W,c,1.6);txt(x,y+5,t,15,c,'middle',700)
def coord(x,y):
    line(x,y,x+54,y,G,2);line(x,y,x,y-38,G,2)
    arrow(x+54,y,-1,G);arrow(x,y-38,1,G,True)
    txt(x+62,y+5,'+X',15,G);txt(x,y-46,'+Y',15,G,'middle')
def holemap(part,X,Y,k,show=True):
    for r in holes:
        if r['part']!=part:continue
        x,y=X(float(r['x_mm'])),Y(float(r['y_mm']))
        d=float(r['nominal_mm']);dia={11:18,8.6:14,6.6:11}.get(d,d)
        col=R if d in (4,8) else (B if d in (11,6.6) else G)
        if '螺母座' in r['note']:col=G
        if dia>d:circ(x,y,k*dia/2,W,col,1.5,'3 2' if d==8.6 else '')
        circ(x,y,k*d/2,W,col,1.6)
        if show:cross(x,y,k*dia/2+3)
def proj(ox,oy,k):
    X=lambda x:ox+k*x
    Y=lambda y:oy-k*y
    def box(a,b,w,h,f=M,c=N,r=0,d=''):
        rect(X(a-w/2),Y(b+h/2),k*w,k*h,f,c,1.7,k*r,d)
    return X,Y,box

# 1. Assembly in plan and folded elevation.
h=begin('总装布置与行程包络','电机在左，工作台位于行程中点。虚线示意台板极限位置。','GA','1:3','总装    /    AX500.step      ·      构件明细见 BOM.csv，参数化几何见 build_cad.py')
k=4/3; X,Y,box=proj(956,434,k)
block(66,145,'01   俯视布置')
coord(102,245)
box(-40,0,900,300,'#f1f5f7',N,8)
for y in (-133,133):
    for x in (-420,-200,0,200,390):circ(X(x),Y(y),12,Z,T);circ(X(x),Y(y),7.3,W,T)
for y in (-90,90):
    box(0,y,780,46,M,T,3);box(0,y,780,20,'#b2cad9',B)
    for x in range(-360,361,60):circ(X(x),Y(y),4,W,B)
for x in (-250,250):
    box(x,-143,34,14,E,G)
    box(x,0,240,260,Z,G,7,'12 6')
box(4.25,0,681.5,20,A,R)
box(357.5,0,25,15,M)
for x in range(-330,335,10):line(X(x-3),Y(10),X(x+3),Y(-10),R,.8)
for x,w in [(-350,27),(350,20)]:
    box(x,0,w+8,76,W,T);box(x,0,w,70,F,B);box(x,0,w,40,'#8eb4c9')
    for xx in ([-357.5,-342.5] if x<0 else [350]):
        for yy in (-27,27):circ(X(xx),Y(yy),6,W,B)
box(-432,0,66,86,F,B,3);box(-460,0,10,82,'#8eb4c9')
box(-518.5,0,91,56,'#405b6e',N,4);box(-469,0,8,60,M)
box(-401,0,74,12,M);box(-432.5,0,33,40,A,R)
box(-432.5,0,5,34,'#f5c891',R)
box(0,0,240,260,'#ecf6fb',B,7)
for x in (-70,70):
    for y in (-90,90):box(x,y,77.5,63,Z,G,2,'5 4')
holemap('T01',X,Y,k,False)
box(0,-132,32,4,A,R)
ct(X(-579),Y(0),X(423),Y(0));ct(X(0),Y(159),X(0),Y(-160))
label(X(0),Y(5),'T01')
dh(X(-350),X(350),Y(37),191,'700　支承参考跨距')
dh(X(-250),X(250),Y(132),229,'500　有效行程')
dv(Y(90),Y(-90),X(390),1532,'180　轨距')
dv(Y(150),Y(-150),X(410),1601,'300')
dh(X(-490),X(410),Y(-150),689,'900　底板')
lead(X(-518),Y(11),190,348,84,'M02  伺服')
lead(X(-432),Y(-17),329,553,115,'D02  膜片联轴器')
lead(X(197),Y(-7),1177,510,1134,'D01  丝杠',R)
lead(X(320),Y(-90),1360,602,1173,'G01  直线导轨',G)
line(60,719,1620,719,L)
block(66,759,'02   纵向高度关系','沿中心线投影，前侧导轨、紧固件及线缆省略')
X,Zz,box=proj(956,975,k)
box(-40,-12,900,24,h)
box(4.25,40,681.5,20,A,R)
box(357.5,40,25,15,M)
for x,w in [(-350,27),(350,20)]:
    box(x,6,w+8,12,M);box(x,36,w,48,F,B)
box(0,83,240,22,F,B)
box(10,41,40,62,E,G);box(-15,40,10,58,A,R)
box(-518.5,40,91,56,'#405b6e');box(-469,40,8,60,M)
box(-432,5,66,10,F,B);box(-460,35.5,10,67,F,B)
box(-404,40,100,12,M);box(-432.5,40,33,40,A,R)
ct(X(-579),Zz(40),X(412),Zz(40))
dv(Zz(94),Zz(-24),X(120),1540,'118　总高')
dh(X(-564),X(410),Zz(-24),1047,'974　主机包络长')
lead(X(-350),Zz(60),548,844,705,'S01  固定端')
lead(X(350),Zz(60),1351,844,1191,'S02  支承端')
lead(X(8),Zz(50),1057,805,1201,'N02  螺母座',G)
txt(1611,744,f'{len(bom)} 种几何件   /   {audit["solids"]} 个实体',16,T,'end')
end()

# 2. Fixed bed and the two facing patterns of one riser.
h=begin('底板与导轨垫梁孔位','B01 孔位沿用整机坐标，原点位于底板几何中心右侧 40。','BED','1:3','B01 / B02    ·    坐标与数量由 holes.csv 核对。螺纹以公称直径表示，深度为设计包络。')
block(65,147,'01   B01 底板上表面')
k=4/3;X,Y,box=proj(894,412,k)
box(-40,0,900,300,'#f5f8fa',N,8)
for y in (-90,90):
    box(0,y,780,46,Z,L,3,'10 5')
    ct(X(-396),Y(y),X(395),Y(y))
ct(X(-505),Y(0),X(435),Y(0));ct(X(0),Y(156),X(0),Y(-157))
holemap('B01',X,Y,k)
dh(X(-490),X(410),Y(150),163,'900')
dh(X(-490),X(0),Y(-150),654,'490　至装配原点')
dh(X(0),X(410),Y(-150),654,'410')
dv(Y(90),Y(-90),X(390),1493,'180')
dv(Y(133),Y(-133),X(390),1549,'266')
dv(Y(150),Y(-150),X(410),1607,'300')
coord(104,370)
txt(120,461,'B01',19,N,'middle',700)
txt(120,492,'厚 24',17,T,'middle')
txt(120,522,'4 × R8',17,T,'middle')
for x,y,t,c in [(-420,133,'B',B),(-330,90,'A',G),(-410,33,'C',G),(-342.5,-27,'D',G),(350,-27,'E',G),(260,-143,'F',R)]:
    line(X(x),Y(y),X(x+24),Y(y+19 if y<0 else y-19),c)
    symbol(X(x+24),Y(y+19 if y<0 else y-19),t,c)
txt(X(0)+11,401,'O',17,B)
txt(155,671,'虚圆为底面沉孔',15,T,'start')
line(60,685,1620,685,L)
grid(66,711,[64,144,357,112,276],['组','对象 / 孔数','X 组合','Y 组合','孔型与方向'],[
 ['A','垫梁底脚 ×16','±330、±270、±150、±30','±90','Ø8.6 通，底沉 Ø14 深 9'],
 ['B','基础接口 ×10','−420、−200、0、200、390','±133','Ø11 通，上沉 Ø18 深 11'],
 ['C','电机座 ×4','−442、−410','±33','上面 M6 深 20'],
 ['D','固定端 ×4','−357.5、−342.5','±27','上面 M6 深 20'],
 ['E','支承端 ×2','350','±27','上面 M6 深 20'],
 ['F','端位单元 ×4','±260、±240','−143','上面 M4 深 13']],43,16)
txt(69,1035,'表中 X 与 Y 分组内两两组合，共 40 孔。底板范围 X = −490 至 410，Y = −150 至 150。',16,T)
txt(69,1060,'修订复核    B 组末列 X 由 400 移至 390，Ø18 沉孔到右端的净壁由 1 增至 410 − 390 − 9 = 11。',16,R)
block(1068,734,'02   B02 垫梁的上下孔系')
note(1069,770,['两件，单件 780 × 46 × 42。局部 Y = 0 为梁中心。','上面 13 × M5 深 19，始末孔各距端面 30。','底面 8 × M8 深 29，X 同 A 组，沿梁中心布置。'],16,27)
txt(1069,874,'局部错位剖面   /   1:1',16,B,'start',650)
X,Y,box=proj(1332,1048,4)
box(0,21,111,42,h)
for x in (-30,30):
    box(x,32.5,5,19,W,B)
    ct(X(x),Y(44),X(x),Y(19))
box(0,14.5,8,29,W,G);ct(X(0),Y(-2),X(0),Y(31))
dh(X(-30),X(0),Y(23),1019,'30')
dv(Y(0),Y(42),X(55.5),1595,'42')
label(X(-30),Y(14),'M5');label(X(30),Y(14),'M5');label(X(0),Y(34),'M8')
end()

# 3. The moving plate, plus two side penetrations.
h=begin('台板与工装安装孔','T01 随台移动。表内 X 为行程中点的坐标，使用时叠加台板位移。','TBL','3:4','T01    /    240 × 260 × 22      ·      俯视图含 30 个顶面孔。两处侧孔见局部图。')
block(65,147,'01   T01 顶面孔系')
k=3;X,Y,box=proj(514,610,k)
box(0,0,240,260,'#f8fafb',N,7)
for x in (-70,70):
    for y in (-90,90):
        box(x,y,77.5,63,Z,L,3,'8 5')
        cross(X(x),Y(y),24)
box(10,0,40,68,Z,L,2,'8 5')
ct(X(-127),Y(0),X(130),Y(0));ct(X(0),Y(135),X(0),Y(-135))
holemap('T01',X,Y,k)
for x in (-10,10):
    for dx in (-2,2):line(X(x+dx),Y(-130),X(x+dx),Y(-115.5),G,1.2,'5 3')
    line(X(x-2),Y(-115.5),X(x+2),Y(-115.5),G,1.2,'5 3')
dh(X(-120),X(120),Y(130),174,'240')
dv(Y(130),Y(-130),X(-120),80,'260')
dv(Y(90),Y(-90),X(109),925,'180')
dv(Y(116.5),Y(63.5),X(90),974,'53')
dh(X(-70),X(70),Y(-122),1043,'140　滑块中心距')
dh(X(-90),X(-50),Y(116.5),315,'40')
dh(X(-45),X(0),Y(42),433,'45')
dh(X(-2),X(20),Y(26),590,'22')
txt(X(-112),Y(-8),'−X',17,B)
txt(X(103),Y(-8),'+X',17,B)
txt(X(4),Y(120),'+Y',17,B)
for x,y,xx,yy,t,col in [(-90,63.5,-107,71,'A',B),(20,-26,34,-15,'B',G),(90,-42,106,-30,'C',R),(-10,-130,-25,-113,'D',G)]:
    line(X(x),Y(y),X(xx),Y(yy),col)
    symbol(X(xx),Y(yy),t,col)
block(1015,173,'02   孔位分组')
grid(1015,200,[54,111,203,190],['组','孔数','X','Y'],[
 ['A','16','±50、±90','±63.5、±116.5'],
 ['B','4','−2、20','±26'],
 ['C','10','0、±45、±90','±42'],
 ['D','2','±10','−130 侧面']],43,16)
note(1016,455,['A 组固定四滑块，B 组固定螺母座。','A、B 组均为 Ø6.6 通，顶面沉孔 Ø11 深 6.5。','C 组供工装使用，M8 名义深 17，底部留 5。','D 组装挡片，M4 侧向名义深 14.5，中心 Z = 83。','虚线外框为下部滑块及螺母座的投影。'],17,30)
line(1015,607,1595,607,L)
block(1015,645,'03   负 Y 侧挡片孔   /   2:1')
X,Y,box=proj(1307,1482,8)
box(0,83,59,22,h)
for x in [-10,10]:
    circ(X(x),Y(83),16,W,G,2);cross(X(x),Y(83),27)
ct(X(-31),Y(83),X(31),Y(83))
dh(X(-10),X(10),Y(83),707,'20')
dv(Y(72),Y(94),X(29.5),1583,'22')
dv(Y(72),Y(83),X(-10),1044,'11')
note(1015,952,['D 孔朝 +Y 钻入，Z = 72 至 94。图示局部宽度截短。','近邻净壁复核：工装孔排由 Y = ±36 移至 ±42，','与相邻 B 组沉孔的净壁由 0.70 增至 6.62。','!仍需核夹紧力、孔口倒角和螺纹有效长度。'],16,29)
end()

# 4. Screw in the common machine coordinate frame.
h=begin('定制阶梯轴与挡圈槽','D01 以工作台行程中点为统一 X 零点。局部放大图仅表示安装接口。','SCR','1:2.5','D01    /    THK SDA2010V-3      ·      参照 THK 图册 k-306、k-308，轴端有定制改动。')
block(66,148,'01   轴向尺寸链')
k=1.6;X,Y,box=proj(890,267,k)
for a,b,d in [(-430,-376.5,12),(-376.5,-336.5,15),(-336.5,345,20),(345,370,15)]:
    box((a+b)/2,0,b-a,d,M)
ct(X(-451),Y(0),X(390),Y(0))
dh(X(-430),X(370),Y(9),190,'800')
dh(X(-430),X(-376.5),Y(-6),329,'53.5')
dh(X(-376.5),X(-336.5),Y(-7.5),329,'40')
dh(X(-336.5),X(345),Y(-10),329,'681.5　公称 Ø20　导程 10')
dh(X(345),X(370),Y(-7.5),329,'25')
for x,a in [(-430,'−430'),(-376.5,'−376.5'),(-336.5,'−336.5'),(0,'0'),(345,'345'),(370,'370')]:
    txt(X(x),364,a,15,T,'middle')
txt(112,364,'X / mm',16,G)
ct(X(0),212,X(0),303);txt(X(0)+10,237,'O',17,B)
symbol(157,267,'A');symbol(1535,267,'B')
line(64,390,1616,390,L)
block(66,428,'02   A 端    /    固定侧 J1 改长    /    2:1')
k=8;X,Y,box=proj(115,620,k)
box(26.75,0,53.5,12,F)
box(73.5,0,40,15,M)
box(100,0,13,20,F)
for x in (53.5,65.5):line(X(x),Y(7.5),X(x),Y(-7.5))
for y in (-6.6,6.6):line(X(53.5),Y(y),X(65.5),Y(y),R)
ct(X(-3),620,X(109),620)
dh(X(0),X(53.5),Y(6),500,'53.5　定制')
dh(X(53.5),X(93.5),Y(7.5),500,'40')
dv(Y(-6),Y(6),X(0),81,'Ø12 h7')
dh(X(53.5),X(65.5),Y(-7.5),734,'12')
label(X(23),Y(1),'夹紧段')
label(X(79),Y(1),'Ø15 h7')
lead(X(61),Y(-6.6),690,736,896,'M15×1 牙段示意',R)
line(1022,402,1022,775,L)
block(1052,428,'03   B 端    /    支承侧 K 改长    /    3:1')
k=12;X,Y,box=proj(1210,620,k)
box(-4,0,8,20,F)
box(5.075,0,10.15,15,M)
box(10.725,0,1.15,14.3,A,R)
box(18.15,0,13.7,15,M)
ct(X(-11),620,X(29),620)
dh(X(0),X(25),Y(7.5),477,'25　定制')
dh(X(0),X(10.15),Y(7.5),515,'10.15')
dv(Y(-7.5),Y(7.5),X(25),1565,'Ø15 h7')
lead(X(10.7),Y(-7.15),1401,759,1590,'槽宽 1.15 / Ø14.3',R)
line(65,797,1615,797,L)
grid(67,827,[190,155,145,188,192],['轴段','起点 X','终点 X','目录参考长','本案长度'],[
 ['联轴器夹持','−430','−376.5','20','53.5'],
 ['固定侧轴颈','−376.5','−336.5','40','40'],
 ['滚道段','−336.5','345','按总长定','681.5'],
 ['支承侧轴颈','345','370','13','25']],43,17)
block(989,851,'04   采购前必须冻结的尺寸')
note(990,891,['保持滚道段不变，标准端部拼接总长为 754.5。','左端加长 33.5，右端加长 12，合计补足 45.5。','槽距从右轴肩量取，勿随轴端加长而移动。','!槽底公差、肩面垂直度、倒角、磨削退刀区和','!有效滚道长度均须由厂家重新审图。'],17,31)
end()

# 5. Nut face, bracket drilling and guide height stack.
h=begin('螺母座与横向高度链','N01 法兰面朝电机。正视孔位采用 Y、Z 坐标，螺母座上面孔位采用 X、Y 坐标。','NUT','多比例','N01 / N02    ·    SAMICK-THK 图册 393-1 第 6–7 页。六孔不等角，润滑口与管路未展开。')
block(64,149,'01   螺母法兰与座体    /    从 −X 向 +X 看    /    3:2')
# End view from the drive: machine +Y is page left, +Z up.
k=6;X,Y,box=proj(338,463,k)
box(0,1,68,62,h)
r=math.sqrt(29**2-22**2)
a=X(-22);b=X(22);u=Y(r);v=Y(-r)
put(f'<path d="M{a} {u} A174 174 0 0 1 {b} {u}V{v} A174 174 0 0 1 {a} {v}Z" fill="{A}" stroke="{R}" stroke-width="2"/>')
circ(X(0),Y(0),18*k,W,R)
circ(X(0),Y(0),10.1*k,M,N)
circ(X(0),Y(0),23.5*k,Z,B,1,'15 4 3 4')
for deg in (0,45,135,180,225,315):
    xx,yy=X(-23.5*math.sin(math.radians(deg))),Y(23.5*math.cos(math.radians(deg)))
    circ(xx,yy,k*3.3,W,R,1.8);cross(xx,yy,25)
cross(338,463,222)
txt(165,451,'+Y',15,B,'start',600,1);txt(347,287,'+Z',15,B,'start',600,1)
dh(X(-34),X(34),Y(32),201,'68　座宽')
dh(X(-22),X(22),Y(-r),690,'44　削边')
dv(Y(-30),Y(32),X(-34),88,'62')
dv(Y(0),Y(32),X(34),603,'32')
lead(X(10),Y(-21.26),472,637,621,'PCD 47',R)
line(661,127,661,712,L)
block(693,149,'02   N02 上表面    /    3:2')
X,Y,box=proj(871,451,6)
box(10,0,40,68,F,B,2)
for x in (-2,20):
    for y in (-26,26):
        circ(X(x),Y(y),18,W,G,1.8);cross(X(x),Y(y),26)
for y in (-18.1,18.1):line(X(-10),Y(y),X(30),Y(y),T,1.4,'9 5')
ct(X(-14),Y(0),X(33),Y(0))
dh(X(-10),X(30),Y(34),201,'40')
dh(X(-2),X(20),Y(26),356,'22')
dv(Y(-26),Y(26),X(20),1096,'52')
lead(X(13),Y(-18.1),891,514,839,'Ø36.2 通',T)
txt(932,688,'X = −10 至 30  /  Y = ±34',16,T,'middle')
line(1134,127,1134,712,L)
block(1160,149,'03   传力与接口')
note(1160,197,[
 'N01   6 × Ø6.6 通，节圆直径 47。',
 '轴线 Y = 0，Z = 40。孔心相对轴线为',
 '(0, ±23.5) 和 (±16.617, ±16.617)。',
 '法兰 Ø58 × 10，法兰后主体长 30。',
 'N02   X 左端面与 N01 共用孔系。',
 '左端 6 × M6 名义深 20，装 F06。',
 '上面 4 × M6 名义深 18，装 F04。',
 '孔心 X = −2、20，Y = ±26。',
 '螺母座上面 Z = 72，底面 Z = 10。',
 '丝杠中心距台板底面 32。',
 '螺母顶部至台板净距 3。',
 '!Ø36.2 孔为调心预留，单侧余量 0.1。',
 '!必须独立找正，复核端面接触、油嘴',
 '!与扳手空间后再确定定位方式。'],17,33)
line(62,730,1618,730,L)
block(66,766,'04   横向组合剖面    /    1:2')
txt(420,766,'错位剖切，省略紧固件、密封和丝杠回流结构。',16,T)
X,Y,box=proj(487,984,2)
box(0,-12,300,24,h)
for y in (-90,90):
    box(y,21,46,42,M)
    box(y,50.75,20,17.5,F,B)
    # Slide shown around the rail.
    box(y,68,63,8,E,G)
    for off in (-16.15,16.15):box(y+off,55.3,11.7,17.4,E,G)
    box(y,62,44,4,E,G)
    ct(X(y),Y(-20),X(y),Y(80))
box(0,83,260,22,F,B)
box(0,41,68,62,h)
circ(X(0),Y(40),36.2,W,N)
circ(X(0),Y(40),20,A,R)
ct(X(-46),Y(40),X(46),Y(40))
dh(X(-90),X(90),Y(68),842,'180')
dv(Y(0),Y(42),X(-113),128,'42')
dv(Y(42),Y(72),X(-121.5),128,'30')
dv(Y(0),Y(94),X(130),837,'94')
dv(Y(0),Y(40),X(34),602,'40')
txt(487,1058,'B01 顶面 Z = 0',15,T,'middle')
grid(895,794,[201,170,317],['高度链','计算','对应结构'],[
 ['台板底面','42 + 30 = 72','垫梁 + 导轨滑块总高'],
 ['丝杠轴线','12 + 28 = 40','支承垫板 + 轴承中心高'],
 ['螺母座对心','72 − 32 = 40','两条尺寸链名义重合'],
 ['台面顶面','72 + 22 = 94','工装支承平面'],
 ['底板至台面','24 + 94 = 118','不含外接工装及线缆']],42,16)
end()

# 6. Motor, coupling and both bearing housings.
h=begin('驱动端与支承安装接口','左侧为伺服，右侧为固定端。螺纹、键槽和轴承内部结构用安装包络表示。','DRV','多比例','松下 MSMF042L1U2M    /    NBK MDS-40C-12-14    /    THK BK15、BF15')
block(66,149,'01   驱动链轴向剖面    /    3:2')
k=6;X,Y,box=proj(214,632,k)
X0=X;X=lambda x:X0(x+465)
def ax(a,b,y1,y2,f=M,c=N):
    rect(X(a),Y(y2),(b-a)*k,(y2-y1)*k,f,c,1.7)
ax(-486,-473,12,68,M)
ax(-473,-465,10,70,h)
ax(-465,-462,15,65,F)
ax(-465,-455,65.025,69,h)
ax(-465,-455,10,14.975,h)
ax(-465,-399,0,10,h)
ax(-465,-435,33,47,F,B)
ax(-430,-376.5,34,46,M)
ax(-376.5,-336.5,32.5,47.5,M)
ax(-336.5,-329,30,50,A,R)
for aa,bb,f1,f2 in [(-449,-435,7,20),(-435,-430,11,17),(-430,-416,6,20)]:
    for sgn in (-1,1):
        ll,hh=sorted((40+sgn*f1,40+sgn*f2))
        ax(aa,bb,ll,hh,A,R)
ax(-367.5,-332.5,0,12,M)
for ll,hh in [(12,24),(56,60)]:ax(-363.5,-336.5,ll,hh,h)
for ll,hh in [(24,32.5),(47.5,56)]:ax(-363.5,-336.5,ll,hh,F,B)
for ll,hh in [(27,32.5),(47.5,53)]:ax(-374.5,-363.5,ll,hh,M)
line(X(-487),Y(0),X(-325),Y(0),N,2.5);ct(X(-488),Y(40),X(-326),Y(40))
dh(X(-465),X(-435),Y(69),184,'30　电机轴')
dh(X(-430),X(-376.5),Y(49),184,'53.5')
dh(X(-449),X(-416),Y(60),231,'33')
dh(X(-363.5),X(-336.5),Y(60),217,'27')
dh(X(-449),X(-435),Y(20),556,'14')
dh(X(-435),X(-430),Y(29),556,'5')
dh(X(-430),X(-416),Y(20),556,'14')
dv(Y(0),Y(40),X(-337),1079,'40')
dv(Y(0),Y(12),X(-367.5),740,'12')
label(X(-409),Y(42),'Ø12 h7')
label(X(-449),Y(41),'Ø14 h6')
lead(X(-442),Y(55),393,318,482,'D02',R)
lead(X(-352),Y(8),946,524,1035,'S21')
txt(X(-465),659,'X −465',16,T,'middle');txt(X(-350),659,'X −350',16,T,'middle')
line(1117,126,1117,672,L)
block(1148,149,'02   电机法兰    /    3:2')
X,Y,box=proj(1375,395,6)
box(0,0,60,60,F,B,3)
circ(1375,395,210,Z,T,1,'13 5 3 5')
circ(1375,395,150,W,N,1.9);circ(1375,395,42,M,N)
j=35/math.sqrt(2)
for x in [-j,j]:
    for z in [-j,j]:circ(X(x),Y(z),13.5,W,B,1.9);cross(X(x),Y(z),22)
cross(1375,395,217)
label(1375,323,'Ø50 h7')
label(1375,480,'PCD 70')
txt(1375,633,'60 方形  /  4 × Ø4.5 通  /  止口伸出 3',17,N,'middle')
txt(1375,661,'对角孔偏置均为 ±24.749，座板对应 M4。',16,T,'middle')
line(60,694,1618,694,L)
block(65,733,'03   BK15 / BF15 底脚孔    /    1:1')
for x,w,t,dx in [(220,27,'BK15',[-7.5,7.5]),(538,20,'BF15',[0])]:
    X,Y,box=proj(x,891,4)
    # Draw with Y horizontal, X vertical to use a common transverse dimension.
    box(0,0,70,w,M)
    box(0,0,40,w,F,B)
    for y in (-27,27):
        for a in dx:
            circ(X(y),Y(a),22,W,N)
            circ(X(y),Y(a),13.2,W,G)
            cross(X(y),Y(a),23)
    dh(X(-27),X(27),Y(max(dx)),788,'54')
    txt(x,980,t+'   /   '+str(len(dx)*2)+' 孔',17,N,'middle',650)
# Separate vertical views are staggered for legibility.
txt(66,1012,'本局部横向为 Y，纵向为 X。BK15 两排间距 15。',16,T)
txt(66,1041,'两座底脚均为 Ø6.6 通，沉孔 Ø11 深 6.5，中心高 28。',16,T)
block(715,733,'04   装配验收要点')
grid(714,760,[179,318,390],['接口','设计数值','复核条件'],[
 ['电机安装座','M01 止口孔 Ø50.05','单边名义 25 μm，需独立找正'],
 ['联轴器','Ø40 × 33，两端各插入 14','单项许用偏心 20 μm，复合偏差减半'],
 ['轴伸与键槽','两轴端面间距 5','夹缝避开键槽，核防滑及夹紧力'],
 ['固定端','底脚 X = −357.5、−342.5','确认预紧与锁紧螺纹有效长度'],
 ['支承端','底脚 X = 350，Y = ±27','确认挡圈和轴向浮动量']],40,16)
txt(718,1037,'电机瞬时峰值 3.82 N·m 高于联轴器额定 3.5 N·m，需核限扭和异常工况。',17,R)
end()

assert len(page)==6
markup="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>AX-500 装配与安装接口图集</title>
<style>
@page{size:420mm 297mm;margin:0}
*{box-sizing:border-box}body{margin:0;background:#d2dde3;color:#163449;font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif}
section{background:white;break-after:page}section:last-of-type{break-after:auto}
svg{display:block}text{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}
@media screen{section{margin:16px auto;max-width:1680px;box-shadow:0 3px 10px #5165705c}svg{width:100%;height:auto}}
@media print{html,body{background:white;margin:0;print-color-adjust:exact}section{width:420mm;height:297mm;overflow:hidden}}
</style><body>""" + ''.join(page)+'</body></html>'
(C/'drawings.html').write_text(markup,encoding='utf-8')
print('SVG: 6 sheets. Validated',len(holes),'hole rows and',len(bom),'BOM rows, STEP',sig[:12])
if '--html-only' in sys.argv:sys.exit(0)
browser=r"""
const path=require('node:path'),url=require('node:url'),fs=require('node:fs')
const {chromium}=(()=>{try{return require('playwright')}catch{return require(path.join(process.env.TASK_NODE_MODULES||path.resolve(path.dirname(process.execPath),'..','node_modules'),'playwright'))}})()
;(async()=>{
 const b=await chromium.launch({channel:process.env.EDGE_CHANNEL||'msedge',headless:true})
 try{
  const p=await b.newPage({offline:true,viewport:{width:1680,height:1188}})
  await p.goto(url.pathToFileURL(path.resolve('cad/drawings.html')).href)
  await p.evaluate(()=>document.fonts.ready)
  const issues=await p.evaluate(()=>{
   const out=[]
   for(const [k,svg] of [...document.querySelectorAll('svg')].entries()){
    const boxes=[...svg.querySelectorAll('text')].map(node=>{let r=node.getBoundingClientRect(),s=svg.getBoundingClientRect();return {txt:node.textContent,x:r.left-s.left,y:r.top-s.top,u:r.right-s.left,v:r.bottom-s.top}})
    for(let i=0;i<boxes.length;i++){
     const a=boxes[i]
     if(a.x<34||a.u>1646||a.y<33||a.v>1156)out.push([k+1,'frame',a])
     for(let j=0;j<i;j++){
      const b=boxes[j],dx=Math.min(a.u,b.u)-Math.max(a.x,b.x),dy=Math.min(a.v,b.v)-Math.max(a.y,b.y)
      if(dx>0.6&&dy>1.6)out.push([k+1,'overlap',a.txt,b.txt,dx,dy])
     }
    }
   }
   return out
  })
  if(issues.length)console.log(JSON.stringify(issues))
  await p.pdf({path:'cad/drawings.pdf',preferCSSPageSize:true,printBackground:true,displayHeaderFooter:false})
  if(issues.length)throw Error('review drawing text conflicts')
  console.log('PDF printed offline, 6 SVGs, no text box conflicts')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
"""
subprocess.run(['node','-'],input=browser.encode(),cwd=D,check=True)
