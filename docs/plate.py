"""AX-500 equivalent Reissner-Mindlin plate; units N, mm, rad.
Rectangular Q4 elements with edge-interpolated shear (MITC4 form).
All springs are bilateral small perturbations around a preloaded interface.
No STEP file, mesh generator, internet or graphical backend is required.
"""
from math import sqrt
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.sparse import coo_matrix, kron, csr_matrix
from scipy.sparse.linalg import splu


HERE = Path(__file__).resolve().parent
E = 68300.0  # Kaiser Aluminum 6061 sheet/coil/plate, SI column
NU = 0.33
SHEAR_FACTOR = 5 / 6
THICK = 22.0
LOAD = 20 * 9.80665
CONTACTS = [(-70, -90), (-70, 90), (70, -90), (70, 90)]
CONTACT_SIZE = (50.5, 63)
MESHES = (10.0, 5.0, 2.5)
CORNERS = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
GAUSS = [-1 / sqrt(3), 1 / sqrt(3)]


def block_matrix(hx, hy, thickness=THICK, modulus=E, nu=NU):
    """Local order is [w down, beta_x, beta_y] at each of SW, SE, NE, NW."""
    if (not np.isfinite([hx,hy,thickness,modulus,nu]).all() or
            min(hx,hy,thickness,modulus)<=0 or not -1 < nu < 0.5):
        raise ValueError("invalid geometry or isotropic material")
    d = modulus*thickness**3 / (12*(1-nu**2))
    bending = d*np.array([[1,nu,0], [nu,1,0], [0,0,(1-nu)/2]])
    shear = SHEAR_FACTOR*modulus*thickness/(2*(1+nu))
    sx,sy = CORNERS.T
    ke = np.zeros((12,12))
    for u in GAUSS:
        for v in GAUSS:
            dx = sx*(1+sy*v)/(2*hx)
            dy = sy*(1+sx*u)/(2*hy)
            b = np.zeros((3,12))
            b[0,1::3],b[1,2::3] = dx,dy
            b[2,1::3],b[2,2::3] = dy,dx
            # x shear sampled on the horizontal edges at their midpoints
            # and interpolated in y. The analogous y shear interpolates in x.
            s = np.zeros((2,12))
            s[0,0::3],s[0,1::3] = dx,-(1+sy*v)/4
            s[1,0::3],s[1,2::3] = dy,-(1+sx*u)/4
            ke += (b.T@bending@b + shear*(s.T@s))*(hx*hy/4)
    return ke


def rectangle(x, y, ke):
    """Assemble a uniform rectangular plate with no supports."""
    corners = np.arange(len(x)*len(y)).reshape((len(y),len(x)))[:-1,:-1].ravel()
    vertices = corners[:,None] + np.array([0,1,len(x)+1,len(x)])[None,:]
    dofs = (vertices[:,:,None]*3 + np.arange(3)).reshape((-1,12)).astype(np.int32)
    rows = np.repeat(dofs,12,axis=1).ravel()
    cols = np.tile(dofs,(1,12)).ravel()
    ndof = len(x)*len(y)*3
    return coo_matrix((np.tile(ke.ravel(),len(corners)),(rows,cols)),
                      shape=(ndof,ndof)).tocsc()


def interval(nodes, center, length):
    """Integral of N_i N_j dx on an exactly clipped 1D patch."""
    left, right = center-length/2,center+length/2
    if length<=0 or left<nodes[0] or right>nodes[-1]:
        raise ValueError("patch outside plate")
    mat = np.zeros((len(nodes),len(nodes)))
    for ix,(x0,x1) in enumerate(zip(nodes[:-1],nodes[1:])):
        a,b = max(left,x0),min(right,x1)
        if b<=a:
            continue
        for g in GAUSS:
            t = ((a+b+g*(b-a))/2-x0)/(x1-x0)
            mat[ix:ix+2,ix:ix+2] += np.outer([1-t,t],[1-t,t])*((b-a)/2)
    return csr_matrix(mat)


def patch(x,y,cx,cy,width,height):
    return kron(interval(y,cy,height),interval(x,cx,width),format='csr')


def fixture(x,y,offset):
    """Unit force, four pads; 20 mm square outside, central 12 mm square void."""
    centers = [(offset+xc,yc) for xc in (-45,45) for yc in (-42,42)]
    f = np.zeros(len(x)*len(y))
    for cx,cy in centers:
        pads = patch(x,y,cx,cy,20,20) - patch(x,y,cx,cy,12,12)
        f += np.asarray(pads.sum(axis=1)).ravel()/(4*(20**2-12**2))
    return f


def solve(h=5.0, stiffness=100.0, thickness=THICK):
    """Two load cases per factorization, stiffness in N/um per whole carriage."""
    if not np.isfinite([h,stiffness]).all() or stiffness<=0 or h<2 or h>20:
        raise ValueError("check grid size or mounting stiffness")
    nx,ny = round(240/h),round(260/h)
    if not (np.isclose(nx*h,240) and np.isclose(ny*h,260)):
        raise ValueError("spacing must tile 240x260 plate")
    x,y = np.linspace(-120,120,nx+1),np.linspace(-130,130,ny+1)
    X,Y = np.meshgrid(x,y)
    coords = np.array([np.ones(X.size),X.ravel(),Y.ravel()])
    K = rectangle(x,y,block_matrix(h,h,thickness))
    footprints = [patch(x,y,cx,cy,*CONTACT_SIZE)*(1000*stiffness/np.prod(CONTACT_SIZE))
                  for cx,cy in CONTACTS]
    seat = sum(footprints)
    K += kron(seat,csr_matrix(np.diag([1.,0.,0.])),format='csc')
    inputs = {'centered':0,'eccentric':45}
    rhs = np.zeros((K.shape[0],2))
    for k,offset in enumerate(inputs.values()):
        rhs[0::3,k]=LOAD*fixture(x,y,offset)
    if not np.allclose(coords @ rhs[::3],LOAD*np.array([[1,1],[0,45],[0,0]]),atol=1e-9):
        raise AssertionError('patch integration lost the applied resultant')
    u = splu(K,permc_spec='MMD_AT_PLUS_A').solve(rhs)
    eq = K@u-rhs
    reports,fields={},{}
    for k,(name,offset) in enumerate(inputs.items()):
        w=u[0::3,k]
        r=seat@w
        # Each patch has its own distributed moment: do not infer it from center times force.
        resultant=coords @ r
        balance=resultant-LOAD*np.array([1,offset,0])
        if max(abs(balance))>2e-4 or not np.isfinite(u).all():
            raise AssertionError('global force/first moment residual')
        supports=np.array([(a@w).sum() for a in footprints])
        support_um=supports/stiffness
        basis=np.array([[1,cx,cy] for cx,cy in CONTACTS])
        plane=np.linalg.lstsq(basis,support_um,rcond=None)[0]
        wi=1000*w
        relative=wi-plane@coords
        pressure=rhs[0::3,k]/LOAD
        fields[name]=wi.reshape(Y.shape)
        # A bilinear patch reaches its extremes at clipped subcell corners.
        # Negative incremental spring displacement only means local unloading.
        interpolate=RegularGridInterpolator((y,x),fields[name])
        local_min=[]
        for cx,cy in CONTACTS:
            hw,hh=np.array(CONTACT_SIZE)/2
            xi=np.unique(np.clip(x,cx-hw,cx+hw))
            yi=np.unique(np.clip(y,cy-hh,cy+hh))
            local_min.append(float(interpolate(np.stack(np.meshgrid(yi,xi),axis=-1)).min()))
        idx=int(np.argmax(wi))
        reports[name]=dict(
            fixture_x_mm=offset,peak_um=float(wi[idx]),min_um=float(wi.min()),
            peak_xy_mm=[float(v) for v in coords[1:,idx]],fixture_mean_um=float(pressure@wi),
            fixture_bending_um=float(pressure@relative),support_slope_x_urad=float(plane[1]*1000),
            support_n=supports.tolist(),support_um=support_um.tolist(),
            support_min_delta_um=local_min,
            force_n=float(resultant[0]),first_moments_nmm=resultant[1:].tolist(),
            balance_n_nmm=balance.tolist(),max_w_residual_n=float(abs(eq[0::3,k]).max()),
            max_rotation_residual_nmm=float(max(abs(eq[1::3,k]).max(),abs(eq[2::3,k]).max())))
    return dict(h_mm=h,dof=K.shape[0],elements=nx*ny,k_n_um=stiffness,
                thickness_mm=thickness,**reports),fields


def benchmark(nx=48):
    """Free-sided strip with nu=0, simply supported on its two end lines.
    Uniform transverse pressure, closed-form Timoshenko solution per unit width.
    """
    L=240.
    x=np.linspace(0,L,nx+1)
    y=np.linspace(0,30,4)
    X,Y=np.meshgrid(x,y)
    K=rectangle(x,y,block_matrix(L/nx,10,nu=0))
    q=0.02
    rhs=np.zeros(K.shape[0])
    rhs[0::3]=q*np.asarray(patch(x,y,L/2,15,L,30).sum(axis=1)).ravel()
    free=np.ones(K.shape[0],dtype=bool)
    free[0::3]=((X>0)&(X<L)).ravel()
    disp=np.zeros(K.shape[0])
    disp[free]=splu(K[free][:,free]).solve(rhs[free])
    exact=(5*q*L**4/(384*E*(THICK**3/12))+
           q*L**2/(8*SHEAR_FACTOR*(E/2)*THICK))
    fe=disp[0::3].reshape(Y.shape)[1,nx//2]
    return dict(elements_x=nx,analytic_um=float(exact*1000),computed_um=float(fe*1000),
                relative_error=float(abs(fe/exact-1)))


def plate_benchmark(h=5):
    """Soft bending/shear coupling checked against a bi-sinusoidal plate solution.
    Simply supported edges here mean zero deflection and tangential section slope.
    The field pressure is q*sin(pi*x/a)*sin(pi*y/b), with a=240 and b=260.
    """
    q=0.01
    x,y=np.linspace(0,240,int(240/h)+1),np.linspace(0,260,int(260/h)+1)
    if not (np.isclose(x[1],h) and np.isclose(y[1],h)):
        raise ValueError("benchmark spacing")
    X,Y=np.meshgrid(x,y)
    K=rectangle(x,y,block_matrix(h,h))
    maskx=(X==0)|(X==240)
    masky=(Y==0)|(Y==260)
    free=np.ones(K.shape[0],dtype=bool)
    free[0::3]=(~(maskx|masky)).ravel()
    free[1::3]=(~masky).ravel()
    free[2::3]=(~maskx).ravel()
    # Analytic pressure integrals with the interior nodal hat functions.
    def hats(nodes):
        k=np.pi/nodes[-1]
        return (2-2*np.cos(k*h))*np.sin(k*nodes)/(h*k*k)
    rhs=np.zeros(K.shape[0])
    rhs[0::3]=q*np.outer(hats(y),hats(x)).ravel()
    u=np.zeros_like(rhs)
    u[free]=splu(K[free][:,free],permc_spec='MMD_AT_PLUS_A').solve(rhs[free])
    k2=(np.pi/240)**2+(np.pi/260)**2
    D=E*THICK**3/(12*(1-NU**2))
    S=SHEAR_FACTOR*E*THICK/(2*(1+NU))
    exact=q/(D*k2**2)+q/(S*k2)
    fe=u[0::3].reshape(Y.shape)[len(y)//2,len(x)//2]
    return dict(h_mm=h,analytic_um=float(exact*1000),computed_um=float(fe*1000),
                relative_error=float(abs(fe/exact-1)))


def evaluate():
    reports=[]
    for h in MESHES:
        row,fields=solve(h)
        reports.append(row)
    baseline=reports[-1]
    changes={k:{m:abs(reports[-2][k][m]/baseline[k][m]-1)
                for m in ('fixture_mean_um','fixture_bending_um','peak_um')}
             for k in ('centered','eccentric')}
    scan=[solve(MESHES[-1],s)[0] for s in (50,300)]
    # Pure stiffness sensitivity, not bolt or tapping-depth approval for a drawing.
    variants=[solve(MESHES[-1],thickness=t)[0] for t in (18,26)]
    return dict(young_mpa=E,nu=NU,thickness_mm=THICK,load_n=LOAD,
                benchmark=benchmark(),navier=plate_benchmark(),meshes=reports,changes=changes,
                sensitivity=scan,thickness_scan=variants,baseline=baseline),fields



def diagram(report,fields):
    """SVG with embedded bilinear color maps and vector dimensions, no external assets."""
    import base64
    import struct
    import zlib
    from xml.sax.saxutils import escape
    # The color ramp is shared; saturation beyond either endpoint must be explicit.
    levels=[-.5,0,.5,1,1.5,2,2.6]
    colors=['#4278af','#e0f2f4','#b2e1d2','#73c8ae','#e7e29e','#f3b065','#d36648']
    def raster(w):
        x=np.linspace(0,w.shape[1]-1,865)
        y=np.linspace(0,w.shape[0]-1,937)
        strip=np.array([np.interp(x,np.arange(len(row)),row) for row in w[::-1]])
        data=np.array([np.interp(y,np.arange(len(col)),col) for col in strip.T]).T
        if data.min()<levels[0] or data.max()>levels[-1]:
            raise ValueError('field exceeds chart limits. Adjust shared scale.')
        channels=[np.interp(data,levels,[int(c[i:i+2],16) for c in colors]) for i in (1,3,5)]
        pixel=np.stack(channels,axis=2).round().astype('uint8')
        def chunk(kind,blob):
            return struct.pack('>I',len(blob))+kind+blob+struct.pack('>I',zlib.crc32(kind+blob))
        png=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',len(x),len(y),8,2,0,0,0))+
             chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in pixel)))+
             chunk(b'IEND',b''))
        return base64.b64encode(png).decode('ascii')
    out=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         'viewBox="0 0 1200 1030" width="1200" height="1030" role="img">',
         '<title>AX-500 检测台板竖向增量位移，居中与右移 45 mm</title>',
         '<rect width="1200" height="1030" fill="#f6f9fa"/>',
         '<defs><linearGradient id="ramp">']
    put=out.append
    for a,b in zip(levels,colors):
        put(f'<stop offset="{(a-levels[0])/(levels[-1]-levels[0]):.5f}" stop-color="{b}"/>')
    put('</linearGradient></defs>')
    dark='#15344a'
    faded='#496579'
    def txt(x,y,s,size=17,ink=dark,anchor='start',weight=400):
        put(f'<text x="{x}" y="{y}" fill="{ink}" font-size="{size}" text-anchor="{anchor}" '
            f'font-family="Microsoft YaHei, PingFang SC, sans-serif" font-weight="{weight}">{escape(str(s))}</text>')
    def line(x,y,a,b,color,width=1,dash=''):
        put(f'<path d="M{x:.2f},{y:.2f} L{a:.2f},{b:.2f}" stroke="{color}" stroke-width="{width}" '
            f'stroke-dasharray="{dash or "none"}" fill="none"/>')
    def box(x,y,w,h,c,fill='none',dash='',width=1.5):
        put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{c}" '
            f'stroke-width="{width}" stroke-dasharray="{dash or "none"}"/>')
    txt(48,43,'AX-500   /   台板竖向位移',29,dark,weight=700)
    txt(48,76,'20 kg 工装增量静载   ·   22 mm 等效铝板   ·   单块刚度假设 100 N/μm',17,faded)
    txt(780,30,'下沉为正，单位 μm',16,faded)
    box(780,38,355,13,'none','url(#ramp)')
    for val in levels:
        txt(780+355*(val+.5)/3.1,73,f'{val:g}',14,faded,'middle')
    box(29,100,1142,600,'#c9dce1','#ffffff')
    for i,(name,ox,heading) in enumerate([('centered',317,'工装居中'),('eccentric',880,'工装右移 45 mm')]):
        m=report['baseline'][name]
        W=fields[name]
        yc=421
        scale=1.8
        def X(x):return ox+x*scale
        def Y(y):return yc-y*scale
        txt(X(-120),132,heading,21,weight=700)
        txt(X(-120),162,'支脚均值 %.3f μm     全板最大 %.3f μm'%(m['fixture_mean_um'],m['peak_um']),17,faded)
        put(f'<image x="{X(-120)}" y="{Y(130)}" width="432" height="468" preserveAspectRatio="none" '
            f'xlink:href="data:image/png;base64,{raster(W)}"/>')
        box(X(-120),Y(130),432,468,dark)
        for xx in [-120,-60,0,60,120]:
            line(X(xx),Y(-130),X(xx),Y(-130)+6,faded)
            txt(X(xx),Y(-130)+25,xx,15,faded,'middle')
        for yy in [-130,-90,0,90,130]:
            line(X(-120)-6,Y(yy),X(-120),Y(yy),faded)
            txt(X(-120)-11,Y(yy)+5,yy,15,faded,'end')
        txt(X(120)+29,Y(-130)+25,'X',15,faded)
        txt(X(-120)-18,Y(130)-16,'Y',15,faded)
        for cx,cy in CONTACTS:
            box(X(cx-25.25),Y(cy+31.5),50.5*scale,63*scale,dark,dash='7 4')
        line(X(-120),yc,X(120),yc,dark,1.4,'6 4')
        for cx in (-45+m['fixture_x_mm'],45+m['fixture_x_mm']):
            for cy in (-42,42):
                box(X(cx-10),Y(cy+10),20*scale,20*scale,dark,width=2.4)
                box(X(cx-6),Y(cy+6),12*scale,12*scale,dark)
        px,py=m['peak_xy_mm']
        put(f'<circle cx="{X(px)}" cy="{Y(py)}" r="6" stroke="white" stroke-width="2.5" fill="#ae391f"/>')
    box(90,718,22,15,dark,dash='5 3')
    txt(122,732,'滑块支承区',16)
    box(295,717,18,18,dark,width=2)
    box(299,721,10,10,dark)
    txt(327,732,'加载方环',16)
    put('<circle cx="514" cy="726" r="6" fill="#ae391f"/>')
    txt(530,732,'最大下沉点',16)
    txt(1100,732,'平面与截面位置单位均为 mm',16,faded,'end')
    txt(48,779,'Y = 0 中线截面   /   下沉量 μm',20,dark,weight=700)
    for i,(label,color) in enumerate([('居中','#086e78'),('偏心','#b64a25')]):
        line(856+i*151,772,899+i*151,772,color,4)
        txt(907+i*151,778,label,17,color)
    def sx(x):return 109+(x+120)/240*993
    def sy(y):return 947-y*54
    for level in [-.5,0,1,2,2.5]:
        line(109,sy(level),1102,sy(level),faded if level==0 else '#c5d9dd')
        txt(93,sy(level)+5,f'{level:g}',15,faded,'end')
    for xx in [-120,-90,-60,-30,0,30,60,90,120]:
        txt(sx(xx),998,xx,15,faded,'middle')
    txt(1130,998,'X',15,faded)
    for name,color in [('centered','#086e78'),('eccentric','#b64a25')]:
        row=fields[name][fields[name].shape[0]//2]
        points=' '.join(f'{sx(a):.2f},{sy(b):.2f}' for a,b in zip(np.linspace(-120,120,len(row)),row))
        put(f'<polyline points="{points}" stroke="{color}" stroke-width="3.5" fill="none"/>')
    put('</svg>')
    return '\n'.join(out)+'\n'


def main():
    report,fields=evaluate()
    chart=diagram(report,fields)
    (HERE/'plate.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,
                                               allow_nan=False)+'\n',encoding='utf-8')
    (HERE/'plate.svg').write_text(chart,encoding='utf-8')
    for label in ('centered','eccentric'):
        d=report['baseline'][label]
        print(label,'mean / peak / relative [um]',*(round(d[k],6) for k in
              ('fixture_mean_um','peak_um','fixture_bending_um')))
    print('strip relative error %',round(report['benchmark']['relative_error']*100,5))
    print('plate relative error %',round(report['navier']['relative_error']*100,5))


if __name__=='__main__':
    main()
