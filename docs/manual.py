"""Build local training notes with embedded relative links. Requires Python-Markdown."""
import sys,re,json,html
from pathlib import Path
D=Path(__file__).resolve().parent;M=D/'manual'
import markdown
mds=['设计复核','选型计算书','安装接口核对','导轨与载荷','台板刚度']
def eng():
    css="""*{box-sizing:border-box}html{scroll-behavior:smooth}body{background:#edf2f4;font:16px/1.85 'Segoe UI','Microsoft YaHei',sans-serif;color:#193349;margin:0}nav{background:#112f46;color:white;padding:12px 4%;display:flex;gap:24px;flex-wrap:wrap;position:sticky;top:0;z-index:4}nav a{color:#aee6e0}section{max-width:1060px;background:white;border:1px solid #d2e0e7;border-radius:12px;margin:20px auto;padding:22px 4%;scroll-margin-top:100px;overflow-wrap:anywhere}h1{font-size:27px;margin:6px 0 15px}h2{font-size:22px;border-top:1px solid #c7d8df;padding-top:20px}h3,b,strong{color:#006b65}a{color:#006a79;text-decoration:none;font-weight:600}a:hover{text-decoration:underline}table{width:100%;display:block;overflow:auto;border-collapse:collapse;font-size:14px}th,td{padding:7px 11px;text-align:left;border:1px solid #d6e2e6}th{background:#12354b;color:white}tr:nth-child(even){background:#f2f7f9}img{max-width:100%}pre{background:#f0f5f8;padding:15px;white-space:pre-wrap;overflow:auto}code{background:#ecf3f6} @media print{nav{display:none}section{break-before:page;max-width:none;border:none;padding:0}td,th{font-size:11px;padding:4px}h2,h3{break-after:avoid}tr{break-inside:avoid}}"""
    sections=[]
    nav='<a href="../index.html">← 实训台</a>'
    for i,name in enumerate(mds):
        md=(D/(name+'.md')).read_text(encoding='utf-8')
        block=markdown.markdown(md,extensions=['tables','fenced_code','sane_lists'])
        def url(m):
            attr,u=m.groups()
            if u.startswith(('https:','http:','#')):return m[0]
            value='#c'+str(mds.index(u[:-3])) if u.endswith('.md') and u[:-3] in mds else '../'+u
            return attr+'="'+value+'"'
        sections.append(f'<section id="c{i}">'+re.sub(r'(href|src)="([^"]+)"',url,block)+'</section>')
        nav+=f'<a href="#c{i}">{name}</a>'
    (M/'engineering.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AX-500 工程计算书</title><style>'+css+'</style><nav>'+nav+'</nav>'+''.join(sections)+'</html>',encoding='utf-8')
    print('Engineering notebook',len(sections),'sections')
eng()
pages=[]
def page(k,h,fig,note,paragraphs,foot,mode='screen'):
    path=fig if '/' in fig or '.' in fig else 'media/'+fig+'.png'
    txt=''.join(f'<div><b>{t}</b><p>{p}</p></div>' for t,p in paragraphs)
    pages.append(f"""<section><div class="cap">AX-500　 /　 精密直线运动台<span>{k}</span></div><h1>{h}</h1>
    <main><div><figure class="{mode}"><img alt="{h}" src="../{path}"></figure><aside>{note}</aside></div>
    <article>{txt}</article></main><footer><span>{foot}</span><em>{len(pages)+1:02d}　/　TOTAL</em></footer></section>""")
page('起步　/　01','先跑一遍 500 mm 的点到点检测任务','station',
'打开 index.html，点「往返一周」。默认从负端预置，正端停留后返回。',[
('任务','把带工装的台板从 X = −250 送到 +250 mm，停稳采样后返回。轴上共有 125 个几何实体。'),
('先观察三个量','台板位置、丝杠转速和电机转矩。切换到 0.1×，留意减速段转矩何时反向。'),
('阅读顺序','第 2–9 页看结构和选型。第 10–13 页做实训。第 14–16 页复核证据和工程边界。')],
'教学概念设计　·　设计输入为本项目设定　·　未进行实物装配和验收')
page('装配　/　02','沿两条路径看懂 34 类零部件','explode',
'爆炸图的间距用于辨认零件。装配关系和孔坐标请看 A3 图册。',[
('承载路径','工装 → T01 台板 → 四个 G02 滑块 → 两根 G01 导轨 → B02 垫梁 → B01 底板。'),
('驱动路径','M02 伺服 → D02 联轴器 → D01 丝杠 → N01 螺母 → N02 连接座 → 台板。'),
('自己验证','点选模型中的零件看编号。拆分显示的端盖和轴承随外购总成供货，不重复采购。')],
'对应文件　cad/AX500.step　·　cad/BOM.csv　·　cad/drawings.pdf 第 1 张')
page('装配　/　03','先定基准面，再闭合高度尺寸链','inside',
'去掉台板后，丝杠只提供轴向驱动，台板姿态由两条导轨约束。',[
('导轨一侧','以底板上表面 Z0 为基准。42 mm 垫梁加上 30 mm 导轨滑块总高，台板下表面在 Z72。'),
('丝杠一侧','12 mm 垫片加上 28 mm 支承中心高，轴线在 Z40。连接座顶面到孔中心还需 32 mm。'),
('高度冲突检查','螺母法兰外径 58 mm，最高点 Z69。台板与法兰只剩 3 mm，改厚度时先查下表面。')],
'支承中心高来自 THK BK15、BF15　·　导轨组合高度来自 HIWIN HG20')
page('接口　/　04','轴径对上了，为什么仍然不能直接订货？','motor',
'电机轴 Ø14，定制丝杠输入端 Ø12。两轴尖名义间隔 5 mm。',[
('长度需要定制','保持中段和两支承位置，标准 J1 / K 端部组合只得 754.5 mm。定制轴总长 800 mm。'),
('止口不能代替找正','设计孔 Ø50.05 与名义止口 Ø50 单边间隔 25 μm，已超过联轴器单项偏心 20 μm。'),
('还要核对扭矩','电机峰值 3.82 N·m 高于 NBK 联轴器常用值 3.5 N·m，需核限扭、键槽与夹持。')],
'参考图　D01 定制阶梯轴　·　安装接口核对第 4–5 节　·　不可据此下单')
page('接口　/　05','台板如何固定，螺母座怎样找正？','nut',
'螺母法兰朝电机。6 个法兰孔按原图分布，不能直接做六等分阵列。',[
('台板连接','16 个 M6 滑块孔，4 个连接座孔。10 个 M8 工装孔用两排 Y = ±42 mm，避开沉孔。'),
('调整空间','连接座 Ø36.2 通孔配螺母 Ø36 名义外廓。留隙用于找正，实际定位仍需量表与图纸。'),
('装配检查','核对螺纹有效啮合、扳手空间、润滑口和全程转矩。螺钉伸出长度不等于有效啮合。')],
'对应图册第 3、5 张　·　台板和螺母座单件 STEP 保留装配坐标')
page('计算　/　06','算一遍速度、转矩和循环时间','manual/cycle.svg',
'曲线由选型计算结果绘制。符号按行程方向，转矩阶跃来自理想梯形速度。',[
('位移和时间','加速 0.1 s 走 12.5 mm。匀速 1.9 s 走 475 mm。对称减速 0.1 s，单程共 2.1 s。'),
('速度和转矩','250 ÷ 10 × 60 = 1,500 r/min。加速需 0.435 N·m，匀速 0.085 N·m，减速 −0.246 N·m。'),
('选型边界','两端各停 0.5 s，循环 5.2 s。RMS 约 0.122 N·m。未计控制整定、冲击和真实稳定时间。')],
'计算书　selection.py　·　工程资料中的驱动选型与四种拒收反例','plot')
page('载荷　/　07','四个滑块不会平均承担偏心载荷','rail',
'导轨中心距 180 mm，前后滑块中心距 140 mm。判断时要看最重和最轻两块。',[
('总质量约束','台板约 3.62 kg，所有平移件约 6.05 kg。加 20 kg 工装后，离 30 kg 输入上限余 3.95 kg。'),
('偏心带来什么','30 kg 总质量下，单块峰值从居中的 106.91 N 升至偏心的 181.83 N。重心偏移 X30、Y40 mm。'),
('反向反力','最轻块约 −24 N。它提示受力方向改变，应核预紧和紧固件，不能直接断言滑块脱开。')],
'载荷取七个工步的准静态计算　·　质量为目录与 CAD 体积估算')
page('分析　/　08','台板的测量点选在哪里？','plate.svg',
'同色标比较 20 kg 工装居中与右移 45 mm 两次静载。下沉为正。',[
('先看工装脚下','四个支脚的平均下沉从 1.259 增至 1.555 μm。右移后全板最大值约 2.511 μm，在右侧自由边。'),
('再看边界假设','单块刚度从 50 改为 300 N/μm，偏心工装平均下沉从 2.335 降至 0.880 μm。应优先测支承刚度。'),
('分清方向','这是等厚无孔板的 Z 向变形。和丝杠 X 向伸长处在不同方向，需要按测量方向分别评估。')],
'9,984 个四节点厚板单元　·　30,555 自由度　·　完整色标见 plate.svg','plot')
page('验证　/　09','零件不相撞，就一定能装吗？','top',
'轨道两端 X = ±390。滑块最外缘为 250 + 70 + 38.75 = 358.75 mm。',[
('实体复核','重新导入 125 个实体，逐件核对有效性、体积和形心。中心位及另外 8 个位置未检出体积干涉。'),
('让错误暴露出来','把轨道缩到 690 mm，滑块越轨 13.75 mm。单独将台板下移 4 mm，法兰重叠约 101 mm³。'),
('还要检查什么','工具可达、线缆弯曲、加工公差、装配顺序和动态变形。离散位置检查不能证明所有状态安全。')],
'几何结果　cad/audit.json　·　九个位置的坐标、轴相位与求交记录可追溯')
page('操作　/　10','用量表读数做一次装配判定','inspect',
'切换到「装配验收」。依次试正常、临界和超差三个按钮，再微调其中一个滑杆。',[
('两项指标','HG20、Z0 条件下，侧基准平行度 25 μm。两轨间距为 180 mm，允许高差按比例为 46.8 μm。'),
('判定例子','24 ± 3 μm 覆盖 21 至 27，区间跨越 25。读数本身低于上限，复测前依然不能确认合格。'),
('工程动作','先确认基准及仪表，再看误差沿行程的分布。±3 是示例假设，真机要另做不确定度评估。')],
'验收对象是轨道装配关系，和下面工单中的双向定位误差分开判定')
page('工单　/　11','A　正向终点 +50 μm，先看斜率','job-A',
'打开「排故实训」，选 A，点「双向测量」。行程读数 0…500 对应 X−250…+250。',[
('看证据','终点正向 +50、反向 +46 μm。两条曲线近似平行上升，彼此只相差 4 μm。'),
('用反例排除','先试调整换向间隙。本例间隙原本就在恢复值，改变不了沿程误差。观察系统拒绝关单。'),
('正确干预','试稳定温度。模型把均匀温差从 8 K 改到 3 K，500 mm 的相对伸长从 48 降到 18 μm。')],
'这是可控的单故障教学工单　·　实际维修要测丝杠本体、反馈标尺与环境温度')
page('工单　/　12','B　同样 +50 μm，方向差却有 64 μm','job-B',
'导出上一单后再切换 B。两张工单的初始正向终点完全相同，不能只拿一个数判断。',[
('看正反两个方向','反向终点 −14 μm，与正向相差 64 μm。两条线的中线终点是 +18 μm。'),
('先做反向试验','稳定温度不会改变本例的方向差。模拟调整换向间隙，观察两条线的间隔是否变小。'),
('真实排查顺序','同温同点反复换向，再比较独立位移、负载、联接和反馈。方向差也可能来自摩擦和时间漂移。')],
'定位误差教学函数　e± = 0.012 × 行程 × 温差 ± 方向差 / 2 + 遍次微扰　·　单位 μm')
page('工单　/　13','维修动作之后，如何证明可以关单？','solved',
'每个完整循环测 11 个位置的正反读数。示例含初检、误修、再修和三次复验，共 66 行。',[
('同一把尺子','峰值 + 2 μm ≤ 25 μm，方向差 + 4 μm ≤ 10 μm。两者同时满足才记一次合格。'),
('复验三次','每次点击「往返复验」都要走完负端到正端再返回。中止不增加次数，超差会清零。'),
('确认和导出','复验通过后手动关单，再导出 CSV。示例是程序回放，亲自做的工单请另外保存。')],
'阈值属于教学设定　·　state_at_export 是导出时整单状态，pass 是每一步的结果')
page('选型　/　14','转速够用，为什么仍会拒绝这套方案？','reject',
'切换底部的四种异常工况。面板只改变计算参数，三维机台始终保留基准方案。',[
('阻力上升','把等效阻力提高到 1,200 N，循环等效转矩约 1.95 N·m，超过 1.27 N·m 的电机额定值。'),
('另外两种机械限制','速度提高到 900 mm/s，丝杠需要 5,400 r/min。总质量增加到 300 kg 时，负载惯量比超过 30。'),
('热伸长也要单列','500 mm 的跨度温差达 8 K 时，自由伸长约 48 μm，超出设定的 20 μm 单项预算。')],
'独立计算示例　·　查看选型对比.csv 的最后四行　·　不得直接用于真机设定')
page('复验　/　15','导出的 66 行记录如何复查？','manual/orders.svg',
'示例 CSV 来自程序回放。每轮 11 个位置，正反两次读数并列，报告的是该位置的模拟误差。',[
('检查初检与误修','工单 A 和 B 正向终点都为 +50 μm。若措施没有解决对应原因，第 2 轮仍然超差。'),
('检查恢复和复验','第 3 轮为正确处理后的初筛。后 3 轮是走完往返的复验。分别检查绝对峰值和同点方向差。'),
('避免只看最终状态','state_at_export 表示导出时整单状态。要判断某一步当时是否合格，请核对该步的 pass 列。')],
'数据来源　checks/example-A.csv 和 checks/example-B.csv　·　两次模拟工单','plot')
page('复盘　/　16','能解释设计取舍，才算做完练习','manual/compare.svg',
'同为 400 W，换 Ø25 可减小受载位移，却会增加加速转矩。三个量分行定标。',[
('现实设备怎样工作','用装配图说明谁承担轴向力、谁负责导向，以及偏载如何影响四个滑块。'),
('依据来自哪里','区分厂商尺寸和额定值、设计假设、计算结果和模拟读数。留一份实际复跑的 CSV。'),
('还差哪些证据','先确认轴端、公差和限扭，再核独立反馈、热循环和重复定位。个人描述只覆盖实际操作过的内容。')],
'计算依据见 manual/engineering.html　·　CAD、代码、测算与回放均由 AI 辅助制作','plot')
def plot(name,body):
    (M/(name+'.svg')).write_text('<svg xmlns="http://www.w3.org/2000/svg" width="740" height="470" viewBox="0 0 740 470" font-family="Microsoft YaHei,sans-serif" font-size="17" fill="#23465b"><rect width="740" height="470" fill="#f1f6f7"/>'+body+'</svg>',encoding='utf-8')
def label(x,y,t,extra=''):
    return f'<text x="{x}" y="{y}" {extra}>{t}</text>'
cases=json.loads((D/'selection.json').read_text(encoding='utf-8'))['cases']
g=cases[0]
s=''
for name,y,mult,code,col in [('线速度  mm/s',133,0.28,['a','b','c'],'#007d77'),('电机转矩  N·m',346,160,[g['accel_nm'],g['cruise_nm'],g['decel_nm']],'#ac5920')]:
    scale=lambda t:80+119*t
    s+=label(30,y-88,name,'font-weight="bold"')
    for x in (0,2.1,2.6,4.7,5.2):
        u=scale(x)
        s+=f'<path d="M{u} {y-80}v160" stroke="#c9d8df" stroke-dasharray="5 4"/>'+label(u,y+103,x,'text-anchor="middle"')
    points=[]
    for i,sign in [(0,1),(2.6,-1)]:
        seq=[(0,0),(.1,250),(2,250),(2.1,0),(2.6,0)] if y==133 else [(0,0),(0,code[0]),(.1,code[0]),(.1,code[1]),(2,code[1]),(2,code[2]),(2.1,code[2]),(2.1,0),(2.6,0)]
        points.extend(f'{scale(i+t)},{y-sign*v*mult}' for t,v in seq)
    s+=f'<path d="M80 {y}h619" stroke="#94afbd"/><polyline fill="none" stroke="{col}" stroke-width="3" points="{" ".join(points)}"/>'+label(50,y+5,'0')
plot('cycle',s+label(173,93,'+250')+label(489,189,'−250')+label(106,291,'+0.435')+label(483,405,'−0.085 匀速')+label(675,466,'秒'))
s=label(36,42,'两种丝杠　/　同为 10 mm 导程、400 W 电机','font-size="21" font-weight="bold"')
for j,(k,t) in enumerate([('elastic_um','轴向受载位移　μm'),('peak_nm','加速转矩　N·m'),('thermal_um','温升 3 K 下的自由伸长　μm')]):
    y=85+130*j
    s+=label(36,y,t)
    for a,idx in enumerate((0,2)):
        v=cases[idx][k];w=475*v/max(g[k],cases[2][k]);b=y+17+a*34
        c=['#01796f','#6f91aa'][a]
        s+=label(36,b+17,'Ø'+str(cases[idx]['diameter_mm']))+f'<rect x="100" y="{b}" width="{w}" height="21" fill="{c}"/>'+label(w+115,b+17,f'{v:.3f}')
plot('compare',s)
css="""@page{size:1240px 800px;margin:0}*{box-sizing:border-box}body{margin:0;background:#dbe5e8;color:#13324b;font:20px/1.56 "Microsoft YaHei","Segoe UI",sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact}section{width:1240px;height:800px;background:#fff;margin:22px auto;padding:40px 50px;position:relative;break-after:page}section:last-child{break-after:auto}section:before{content:"";display:block;position:absolute;top:0;left:0;width:100%;height:9px;background:linear-gradient(to right,#088177 28%,#11344e 28%)}.cap,footer{display:flex;justify-content:space-between;align-items:center;color:#456376;font-size:16px;letter-spacing:1px;font-weight:bold}.cap span{color:#007468}h1{margin:14px 0 21px;font-size:38px;line-height:1.4;letter-spacing:.5px}main{display:grid;grid-template-columns:698px 400px;gap:42px}figure{margin:0;width:698px;height:466px;display:flex;align-items:center;justify-content:center;border:1px solid #c6d6df;overflow:hidden;background:#f5f9fa;border-radius:8px}img{display:block;width:100%}figure.plot img{max-height:100%;object-fit:contain}figure.paper img{align-self:flex-start}aside{color:#34586e;font-size:18px;margin-top:17px;padding-left:14px;border-left:4px solid #138178}article div{margin-bottom:22px}article b{color:#006f66;font-size:22px}article p{margin:5px 0 0;line-height:1.63;font-size:19px}footer{letter-spacing:0;font-weight:400;position:absolute;left:50px;right:50px;bottom:27px;border-top:1px solid #cadbe2;padding-top:14px}footer em{font-style:normal;color:#006d65;font-weight:700}@media print{section{margin:0}}"""
(M/'guide.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>AX-500　装配、选型与故障实训</title><style>'+css+'</style><body>'+''.join(pages).replace('TOTAL',str(len(pages)))+'</body></html>',encoding='utf-8')
print('Guide',len(pages),'pages')

import csv
s=label(30,43,'模拟工单　/　每步的最大绝对误差，μm','font-size="21" font-weight="bold"')
for i,case in enumerate('AB'):
    rows=list(csv.DictReader((D/'checks'/('example-'+case+'.csv')).open(encoding='utf-8-sig')))
    vals=[max(abs(float(row[j])) for row in rows if int(row['step'])==k for j in ['forward_um','reverse_um']) for k in range(1,7)]
    y=204+i*178
    s+=label(26,y-50,case,'font-size="26" font-weight="bold"')
    for j,v in enumerate(vals):
        x=j*105+88
        color='#c06025' if v+2>25 else '#01766e'
        s+=f'<rect x="{x}" y="{y-v*2}" width="65" height="{v*2}" fill="{color}"/>'
        s+=label(x+9,y-v*2-9,format(v,'.2f'))+label(x+5,y+24,['初检','误修','调整','复验 1','复验 2','复验 3'][j])
    s+=f'<path d="M75 {y-46}h619" stroke="#435e74" stroke-width="2" stroke-dasharray="4 5"/>'
plot('orders',s+label(35,450,'虚线为峰值判据扣除余量后的 23 μm。方向差另行判断。'))
