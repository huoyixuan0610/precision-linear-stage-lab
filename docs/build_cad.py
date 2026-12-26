"""AX-500 design study, mm. CadQuery 2.8.0, Python 3.12.
Build installed solids once, then export both STEP and the browser's triangle mesh.
Reference origin = base top under table centre. Model threads as nominal cylinders.
"""
from pathlib import Path
import json, base64, struct, csv, math, itertools, sys
import cadquery as cq
from cadquery import Vector as V
from collections import Counter
D=Path(__file__).resolve().parent
OUT=D/'cad'
def xyz(x,y,z):return (x,y,z)
def box(a,b,c,x,y,z,r=0):
    b1=cq.Workplane('XY').box(a,b,c)
    if r:b1=b1.edges('|Z').fillet(r)
    return b1.val().translate((x,y,z))
def cyl(d,h,x,y,z,axis=2):
    p=[x,y,z];p[axis]-=h/2
    return cq.Solid.makeCylinder(d/2,h,V(*p),V(*[(axis==i)*1. for i in range(3)]))
def cut(s,holes):
    return s.cut(*holes).clean() if holes else s
def union(*shapes):
    return shapes[0].fuse(*shapes[1:]).clean()
def bolt(d,h,l,cap,head,dir=2):
    # reference at the underside of the screw head. Positive axis above head seat.
    at=lambda v:[v if i==dir else 0 for i in range(3)]
    b=union(cyl(d,h,*at(-h/2),dir),cyl(cap,head,*at(head/2),dir))
    socket=cq.Workplane('XY').polygon(6,l/math.cos(math.pi/6)).extrude(head*.62).val().translate((0,0,head*.42))
    if dir==0:socket=socket.rotate((0,0,0),(0,1,0),90)
    return b.cut(socket)
def hexagon(d,w,x,y,z):
    return cq.Workplane('YZ').polygon(6,d).extrude(w).val().translate((x-w/2,y,z))
def join_file(file,rows):
    with file.open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
mat={'dark':'243C54','base':'647D91','al':'B7CAD7','bright':'DBE6EC','steel':'869EAE','rail':'A9C3D4','teal':'079891','blue':'236AA0','red':'CE5143','gold':'D99338','brass':'EDB45C','black':'182839','green':'43BA8D','tint':'477590'}
parts={}; instances=[]; holes=[]
def part(key,name,group,model,color,desc,source,motion='fixed',explode=(0,0,0)):
    if key in parts:raise ValueError(key)
    assert model.isValid() and len(model.Solids())==1,(key,model.isValid(),len(model.Solids()))
    parts[key]=dict(name=name,group=group,color=mat[color],spec=desc,basis=source,motion=motion,exp=explode,shape=model)
def put(k,*pos):
    instances.append([k,*(pos or (0,0,0))])
def hole(part,x,y,d,note):
    holes.append(dict(part=part,x_mm=round(x,4),y_mm=round(y,4),nominal_mm=d,note=note))
# Drilling patterns in global XY at centre. X parallel to the screw.
railY=(-90,90);railX=range(-360,361,60)
padsX=(-330,-270,-150,-30,30,150,270,330)
plateXY=list(itertools.product((-90,-50,50,90),(-116.5,-63.5,63.5,116.5)))
nutXY=list(itertools.product((-2,20),(-26,26)))
fixtureXY=list(itertools.product((-90,-45,0,45,90),(-42,42)))
def structure():
    pockets=[]
    for x,y in itertools.product(padsX,railY):
        pockets.extend([cyl(8.6,26,x,y,-12),cyl(14,10,x,y,-20)])
        hole('B01',x,y,8.6,'底面沉孔 Ø14 深9，M8×40 从底面装入垫梁')
    for x,y in itertools.product((-420,-200,0,200,390),(-133,133)):
        pockets.extend([cyl(11,26,x,y,-12),cyl(18,12,x,y,-5)])
        hole('B01',x,y,11,'上沉孔 Ø18 深11，基础安装接口，不含地脚件')
    for x,y,d in bearing_xy+mount_xy:
        pockets.append(cyl(d,21,x,y,-9.5));hole('B01',x,y,d,f'M{d}名义，深20')
    for x,y in itertools.product((-260,-240,240,260),(-143,)):
        pockets.append(cyl(4,14,x,y,-6));hole("B01",x,y,4,"侧向检测支座 M4 名义深13")
    base=cut(box(900,300,24,-40,0,-12,8),pockets)
    part('B01','底板','bed',base,'base','900 × 300 × 24，中心 X−40','自拟铝合金板，基础全支撑',explode=(0,0,-120));put('B01')
    rib=cut(box(780,46,42,0,0,21,3),[cyl(5,20,x,0,33) for x in railX]+[cyl(8,30,x,0,14) for x in padsX])
    part('B02','导轨垫梁','bed',rib,'al','780 × 46 × 42','自拟，顶面配磨并找平',explode=(0,0,-50))
    part('F01','垫梁底螺栓','bed',bolt(8,40,6,13,8).rotate((0,0,0),(1,0,0),180),'black','M8 × 40','简化内六角',explode=(0,0,-160))
    for y in railY:
        put('B02',0,y,0)
        for x in padsX:put('F01',x,y,-15)
    for x in railX:hole('B02',x,0,5,'上面 M5 名义深19')
    for x in padsX:hole('B02',x,0,8,'底面 M8 名义深29')
    rail=cut(box(780,20,17.5,0,0,50.75),
        [cyl(4,782,0,y,z,0) for y in (-10,10) for z in (49,55)]+
        [cyl(6,20,x,0,51) for x in railX]+[cyl(9.5,10,x,0,56) for x in railX])
    part('G01','直线导轨','guide',rail,'rail','HGR20R，780，13孔，节距60','HIWIN 外廓及孔，滚道示意',explode=(0,0,18))
    part('F02','导轨螺钉','guide',bolt(5,20,4,8.5,5),'dark','M5 × 20','简化内六角',explode=(0,0,60))
    for y in railY:
        put('G01',0,y,0)
        for x in railX:put('F02',x,y,51)
    # HGW20CC outer envelope and mounting interfaces, return channels not modelled
    notch=box(90,20.6,20,0,0,50)
    block=cut(union(box(50.5,44,25.4,0,0,59.3,2),box(50.5,63,8,0,0,68,2)),
              [notch]+[cyl(6,10,x,y,68) for x in (-20,20) for y in (-26.5,26.5)])
    seal=box(13.5,42,24.4,0,0,58.8,2).cut(notch)
    part('G02','法兰滑块本体','guide',block,'teal','HGW20CC，含端盖长77.5，宽63','HIWIN 安装外廓，螺孔名义','slide',(0,0,60))
    part('G03','滑块回流端盖','guide',seal,'dark','每滑块两端各一件','随滑块供货，分件仅示意','slide',(0,0,60))
    for x,y in itertools.product((-70,70),railY):
        put('G02',x,y,0)
        for s in (-1,1):put('G03',x+s*32,y,0)
    plate=box(240,260,22,0,0,83,7)
    pockets=[]
    for x,y in plateXY+nutXY:
        pockets.extend([cyl(6.6,24,x,y,83),cyl(11,8,x,y,91.5)])
        hole('T01',x,y,6.6,'顶面沉孔 Ø11 深6.5，'+('滑块' if (x,y) in plateXY else '螺母座'))
    for x,y in fixtureXY:
        pockets.append(cyl(8,18,x,y,86));hole('T01',x,y,8,'工装 M8 名义深17')
    pockets += [cyl(4,15,x,-123,83,1) for x in (-10,10)]
    plate=cut(plate,pockets)
    part('T01','检测台板','table',plate,'bright','240 × 260 × 22，10 个工装接口','自拟铝合金，未装夹具','slide',(0,0,155));put('T01')
    part('F03','台板至滑块','table',bolt(6,25,5,10,6),'dark','M6 × 25','穿过台板后伸出9.5，须核螺纹及底隙','slide',(0,0,205))
    part('F04','台板至螺母座','table',bolt(6,30,5,10,6),'dark','M6 × 30','简化内六角','slide',(0,0,205))
    for x,y in plateXY:put('F03',x,y,87.5)
    for x,y in nutXY:put('F04',x,y,87.5)

bearing_xy=[(x,y,6) for x in (-357.5,-342.5,350) for y in (-27,27)]
mount_xy=[(x,y,6) for x in (-442,-410) for y in (-33,33)]
def supports():
    for n,x,w,xs,typ,cap in [('1',-350,27,[-7.5,7.5],'BK15','固定'),('2',350,20,[0],'BF15','支承')]:
        seat=union(box(w,70,38,0,0,31,2),box(w,40,11,0,0,54.5,2))
        sp=box(w+8,76,12,0,0,6,2)
        for a,b in itertools.product(xs,(-27,27)):
            seat=cut(seat,[cyl(6.6,40,a,b,31),cyl(11,8,a,b,47.5)])
            sp=sp.cut(cyl(6.6,14,a,b,6))
            put('F05',x+a,b,43.5)
        seat=seat.cut(cyl(32,w+2,0,0,40,0))
        bearing=cyl(32,w if n=='1' else 9,0 if n=='1' else -.5,0,40,0).cut(cyl(15,w+2,0,0,40,0))
        part('S0'+n,cap+'座','support',seat,'tint',typ+'，中心高28，宽70','THK 接口，内部轴承等效',explode=(0,0,42))
        part('S1'+n,cap+'轴承等效环','support',bearing,'steel','内孔 Ø15','随座供货，非独立选型',explode=(0,0,42))
        part('S2'+n,cap+'座垫片','support',sp,'al','厚12，垫后轴心高40','自拟精磨垫板',explode=(0,0,12))
        for t in ('0','1','2'):put('S'+t+n,x,0,0)
    collar=union(cyl(26,6,-366.5,0,40,0),hexagon(26,5,-372,0,40)).cut(cyl(15,20,-372,0,40,0))
    part('S03','锁紧端等效件','support',collar,'steel','M15×1 接口，轴端台阶简化','锁紧件与隔圈合并表示','spin',(0,0,42));put('S03')
    part('S04','支承端挡圈','support',cyl(22,1,355.65,0,40,0).cut(cyl(14.3,4,355.65,0,40,0)),'black','止动槽 Ø14.3','挡圈外径示意，轴向间隙待校','spin',(0,0,42));put('S04')
    shaft=union(cyl(20,681.5,4.25,0,40,0),cyl(15,25,357.5,0,40,0),cyl(15,40,-356.5,0,40,0),cyl(12,53.5,-403.25,0,40,0))
    shaft=shaft.cut(cyl(16,1.15,355.725,0,40,0).cut(cyl(14.3,2,355.725,0,40,0)))
    part('D01','滚珠丝杠','drive',shaft,'rail','SDA2010V-3，公称 Ø20 × 导程10','THK 额定数据，800 定制阶梯轴，滚道为网页指示线','spin',(0,0,42));put('D01')
    part('F05','支承安装螺栓','support',bolt(6,60,5,10,6),'dark','M6 × 60','基板名义啮合16.5',explode=(0,0,85))

def nut():
    # SDA2010V-3 view along X. Two vertical holes plus four diagonals.
    flange=cyl(58,10,-15,0,40,0).intersect(box(12,44,64,-15,0,40))
    nut=union(flange,cyl(36,30,5,0,40,0)).cut(cyl(20.2,44,0,0,40,0))
    mount=box(40,68,62,10,0,41,2).cut(cyl(36.2,44,10,0,40,0))
    for x,y in nutXY:
        mount=mount.cut(cyl(6,19,x,y,63.5))
    axial_bolt=bolt(6,25,5,10,6,0).rotate((0,0,0),(0,0,1),180)
    part('F06','螺母法兰螺钉','nut',axial_bolt,'dark','M6 × 25，6 件','螺纹简化，工具空间待复核','slide',(-105,0,42))
    for angle in (0,45,135,180,225,315):
        y,z=23.5*math.sin(math.radians(angle)),40+23.5*math.cos(math.radians(angle))
        nut=nut.cut(cyl(6.6,12,-15,y,z,0))
        mount=mount.cut(cyl(6,21,-.5,y,z,0))
        put('F06',-20,y,z)
    part('N01','滚珠螺母','nut',nut,'brass','SDA2010V-3，法兰 Ø58，削边44，孔圆47','随丝杠，回流与油口省略','slide',(-45,0,42));put('N01')
    part('N02','螺母连接座','nut',mount,'blue','40 × 68 × 62，孔 Ø36.2','自拟，顶面至轴线32；孔隙只供调整，装配需量表找正','slide',(60,0,42));put('N02')

def drive():
    # The servo's output flange, pilot and shaft geometry define the adapter.
    h=35/math.sqrt(2)
    cap=box(8,60,60,-469,0,40,3)
    # Foot and web, motor end sits on X=-465.
    mount=union(box(66,86,10,-432,0,5,3),box(10,82,67,-460,0,35.5,2))
    mount=mount.cut(cyl(50.05,14,-460,0,40,0))
    for x,y,d in mount_xy:
        mount=mount.cut(cyl(6.6,14,x,y,5))
        put('F07',x,y,10)
    part('F07','电机座脚螺钉','motor',bolt(6,25,5,10,6),'dark','M6 × 25','向底板啮合15',explode=(0,0,55))
    s4=bolt(4,16,3,7,4,0).rotate((0,0,0),(0,0,1),180)
    part('F08','电机法兰螺钉','motor',s4,'steel','M4 × 16','PCD 70，简化内六角',explode=(-185,0,0))
    for y,z in itertools.product((-h,h),repeat=2):
        mount=mount.cut(cyl(4,13,-460,y,40+z,0))
        cap=cap.cut(cyl(4.5,10,-468,y,40+z,0))
        put('F08',-473,y,40+z)
    part('M01','伺服安装座','motor',mount,'tint','66 × 86 × 69，止口 Ø50.05','自拟通孔，止口公差及找正待定',explode=(-25,0,0));put('M01')
    # Motor envelope includes connector bosses as integral schematic tips
    body=union(box(91,56,56,-518.5,0,40,5),box(19,19,11,-546,0,72,3),box(21,20,13,-500,0,73,3))
    body=cut(body,[cyl(10,93,-518.5,y,40+z,0) for y,z in itertools.product((-h,h),repeat=2)])
    part('M02','交流伺服','motor',body,'black','MINAS A6，MSMF042L1U2M，400 W','松下机身包络，接头示意',explode=(-135,0,0));put('M02')
    cap=union(cap,cyl(50,3,-463.5,0,40,0))
    part('M03','伺服前法兰','motor',cap,'steel','60 方，止口 Ø50 × 3，PCD70','随电机，法兰厚度建模假设',explode=(-135,0,0));put('M03')
    part('M04','输出轴','motor',cyl(14,27,-448.5,0,40,0),'bright','Ø14，伸出30，止口外27','随电机，省略键槽与中心孔','spin',(-135,0,0));put('M04')
    # COUPLING

    cpl=union(cyl(40,14,-442,0,40,0),cyl(34,5,-432.5,0,40,0),cyl(40,14,-423,0,40,0))
    cpl=cut(cpl,[cyl(14,16,-442,0,40,0),cyl(12,16,-423,0,40,0),cyl(22,5,-432.5,0,40,0)])
    for x in (-442,-423):
        cpl=cpl.cut(box(14,1,19,x,0,54))
    part('D02','膜片联轴器','drive',cpl,'gold','MDS-40C-12-14，Ø40 × 33','NBK 双孔外廓，膜片／夹紧缝简化，需限扭与键槽核实','spin',(-75,0,28));put('D02')
def limit():
    flag=cut(box(32,4,60,0,-132,62,1),[cyl(4.4,6,x,-132,83,1) for x in (-10,10)])
    part('P01','检测挡片','sensor',flag,'gold','32 × 4 × 60，固定于台板侧壁','自拟，检测点示意','slide',(0,-45,155));put('P01')
    part('F09','挡片螺钉','sensor',bolt(4,12,3,7,4).rotate((0,0,0),(1,0,0),90),'dark','M4 × 12','啮合8','slide',(0,-75,155))
    for x in (-10,10):put('F09',x,-134,83)
    pedestal=union(box(34,14,7,0,-143,3.5,2),box(12,14,39,0,-143,26.5,1))
    pedestal=cut(pedestal,[cyl(4.5,9,x,-143,3.5) for x in (-10,10)])
    part('P02','端位检测单元','sensor',pedestal,'teal','检测中心 X ±250，侧向间隔2','自拟原点／终点靶标示意，非限位保护',explode=(0,-40,0))
    part('F10','检测单元螺钉','sensor',bolt(4,16,3,7,4),'dark','M4 × 16','啮合9',explode=(0,-40,36))
    for x in (-250,250):
        put('P02',x,0,0)
        for a in (-10,10):put('F10',x+a,-143,7)

def assemble():
    supports();structure();drive();nut();limit()
    counts=Counter(k for k,*_ in instances)
    a=cq.Assembly(name='AX500')
    bom=[];mesh={}
    for k,r in sorted(parts.items()):
        c=r['color'];sh=r['shape'];n=counts[k]
        bom.append(dict(ID=k,名称=r['name'],数量=n,规格=r['spec'],依据与边界=r['basis'],单件几何体积_cm3=round(sh.Volume()/1000,3)))
        if k in ('T01','N02','B01','M01'):cq.exporters.export(sh,str(OUT/(k+'.step')))
        vertices,faces=sh.tessellate(0.07,0.24)
        def pack(seq,fmt):
            flat=list(itertools.chain.from_iterable(seq))
            return base64.b64encode(struct.pack('<'+str(len(flat))+fmt,*flat)).decode()
        mesh[k]={**{field:r[field] for field in r if field!='shape'},'count':n,
                 'v':pack([v.toTuple() for v in vertices],'f'),'f':pack(faces,'I')}
    for i,(k,x,y,z) in enumerate(instances):
        data=parts[k];color=data['color']
        a.add(data['shape'],name=k+'_'+str(i+1),loc=cq.Location(V(x,y,z)),
              color=cq.Color(*(int(color[i:i+2],16)/255 for i in (0,2,4))))
    join_file(OUT/'BOM.csv',bom);join_file(OUT/'holes.csv',holes)
    a.export(str(OUT/'AX500.step'))
    print('Exported',len(parts),'prototypes,',len(instances),'solids,',len(holes),'holes',flush=True)
    payload=dict(parts=mesh,instances=instances)
    (D/'assets'/'cad.js').write_text('window.CAD='+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
if __name__=='__main__':assemble()
