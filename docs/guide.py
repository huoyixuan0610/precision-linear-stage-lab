"""AX-500 four-carriage reactions, fit and installation checks (N, mm, s).
For the sources, assumptions and limits see 导轨与载荷.md. No machine control.
"""
import json
from math import isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = 9.80665
RAIL_Y = 90.0
BLOCK_X = 70.0
STROKE = 500.0
RAIL_LENGTH = 780.0
SCREW_Z = 40.0
CONTACT_Z = 57.0
STATIC_TARGET = 3.0  # Project screening criterion, not a universal pass threshold.
CATALOG = dict(
    block="HGW20CCZ0H", rail="HGR20R", block_length_mm=77.5,
    block_width_mm=63, total_height_mm=30, pitch_x_mm=40, pitch_y_mm=53,
    block_kg=0.4, rail_kg_m=2.21, c_n=27100, c0_n=36680,
    alt_c0_n=27760, rail_pitch_mm=60, end_min_mm=7, end_max_mm=53,
    rail_width_mm=20, rail_height_mm=17.5, rail_counterbore_depth_mm=8.5,
    parallelism_um=25.0, height_at_500_um=130.0, preload="Z0")
CORNERS = tuple((s,t) for s in (-1,1) for t in (-1,1))


def finite(*xs):
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(v) for v in xs):
        raise ValueError("require finite scalar inputs")


def geometry(length=RAIL_LENGTH, stroke=STROKE, end=30.0):
    """Symmetric rail cut, hole grid, end and edge distances. No CAD kernel needed."""
    finite(length,stroke,end)
    if min(length,stroke,end)<=0:
        raise ValueError("nonpositive dimensions")
    pitch=CATALOG['rail_pitch_mm']
    intervals=(length-2*end)/pitch
    pattern=(CATALOG['end_min_mm']<=end<=CATALOG['end_max_mm'] and
             intervals.is_integer() and 0<intervals<=100)
    holes=[-length/2+end+i*pitch for i in range(int(intervals)+1)] if pattern else []
    plate_xy=[[s*BLOCK_X+i*CATALOG['pitch_x_mm']/2,t*RAIL_Y+j*CATALOG['pitch_y_mm']/2]
              for s,t in CORNERS for i,j in CORNERS]
    plate_edge=min(min(120-abs(x),130-abs(y)) for x,y in plate_xy)-11/2
    clearance=length/2-stroke/2-BLOCK_X-CATALOG['block_length_mm']/2
    return dict(rail_length_mm=length, stroke_mm=stroke, end_mm=end,
                rail_y_mm=[-RAIL_Y,RAIL_Y], block_x_mm=[-BLOCK_X,BLOCK_X],
                rail_z_mm=42, table_z_mm=72, rail_holes_x_mm=holes,
                table_holes_xy_mm=plate_xy, end_clearance_mm=clearance,
                nominal_m5_entry_mm=20-(CATALOG['rail_height_mm']-CATALOG['rail_counterbore_depth_mm']),
                nominal_m6_entry_mm=25-(22-6.5),
                plate_counterbore_edge_mm=plate_edge,
                block_gap_mm=2*BLOCK_X-CATALOG['block_length_mm'],
                net_rail_kg=2*length/1000*CATALOG['rail_kg_m'],
                four_blocks_kg=4*CATALOG['block_kg'], pattern_ok=pattern,
                fits=bool(pattern and clearance>0 and plate_edge>0))


def reaction(mass, cx, cy, cz, accel, drag, roll_nm=0.0):
    """Rigid carriage, identical stiffnesses, point supports, bilateral ball contacts.
    drag is signed like travel. The physical resistance on the moving table is -drag.
    """
    finite(mass,cx,cy,cz,accel,drag,roll_nm)
    if mass<=0:
        raise ValueError("mass must be positive")
    w=mass*G
    ma=mass*accel
    # Required sums of x*Rz, y*Rz, x*Ry, with drive force applied at SCREW_Z.
    pitch=w*cx-ma*(cz-SCREW_Z)-drag*(CONTACT_Z-SCREW_Z)
    roll=w*cy-roll_nm*1000
    yaw=-ma*cy
    blocks=[]
    for sx,sy in CORNERS:
        rz=(w+sx*pitch/BLOCK_X+sy*roll/RAIL_Y)/4
        ry=sx*yaw/(4*BLOCK_X)
        blocks.append(dict(x_mm=sx*BLOCK_X, y_mm=sy*RAIL_Y, rz_n=rz, ry_n=ry,
                           pe_n=abs(rz)+abs(ry)))
    return dict(accel_m_s2=accel, drag_n=drag, drive_n=ma+drag,
                roll_input_nm=roll_nm, pitch_sum_nmm=pitch,
                roll_sum_nmm=roll,yaw_sum_nmm=yaw,blocks=blocks)


def cycle(cx=30,cy=40,cz=160,mass=30,acceleration=2.5,resistance=20,roll_nm=0.0):
    finite(acceleration,resistance)
    if acceleration<=0 or resistance<0:
        raise ValueError("invalid acceleration or resistance")
    phases={'rest':reaction(mass,cx,cy,cz,0,0,roll_nm)}
    for direction,key in ((1,'forward'),(-1,'return')):
        for sign,stage in ((1,'accel'),(0,'cruise'),(-1,'decel')):
            phases[key+'_'+stage]=reaction(mass,cx,cy,cz,direction*sign*acceleration,
                                          direction*resistance,roll_nm)
    pairs=[(name,b) for name,p in phases.items() for b in p['blocks']]
    label,worst=max(pairs,key=lambda pair:pair[1]['pe_n'])
    p=worst['pe_n']
    mn=min(b['rz_n'] for _,b in pairs)
    return dict(cg_mm=[cx,cy,cz],mass_kg=mass,peak_n=p,reverse_min_n=mn,
                reversed_vertical=mn<0,worst_phase=label,worst=worst,
                margin=CATALOG['c0_n']/p,alt_margin=CATALOG['alt_c0_n']/p,
                static_screen=min(CATALOG['c0_n'],CATALOG['alt_c0_n'])/p>=STATIC_TARGET,
                phases=phases)


def alignment(p_um,s_um,u_um=3):
    """Example guard band, no conformity statement or measured instrument capability."""
    finite(p_um,s_um,u_um)
    if min(p_um,s_um,u_um)<0:
        raise ValueError("use magnitudes for tolerances and uncertainty")
    plim=CATALOG['parallelism_um']
    slim=CATALOG['height_at_500_um']*(2*RAIL_Y)/500
    status='review'
    if p_um+u_um<=plim and s_um+u_um<=slim:
        status='inside'
    elif p_um-u_um>plim or s_um-u_um>slim:
        status='outside'
    return dict(p_um=p_um,s1_um=s_um,uncertainty_um=u_um,
                p_limit_um=plim,s1_limit_um=slim,status=status)


def assess():
    return dict(catalog=CATALOG,geometry=geometry(),nominal=cycle(),
                centered=cycle(0,0),offset=cycle(60,80),
                roll_envelope_peak_n=max(cycle(roll_nm=q)['peak_n'] for q in (-.25,.25)),
                short_rail=geometry(length=690,end=15),
                alignment=[alignment(12,18),alignment(24,45),alignment(32,58)])


if __name__=='__main__':
    r=assess()
    (HERE/'guide.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,
                                               allow_nan=False)+'\n',encoding='utf-8')
    for name in ('nominal','centered','offset'):
        c=r[name]
        print(name,c['worst_phase'],*[round(c[key],4) for key in
                                     ('peak_n','reverse_min_n','margin','alt_margin')])
    print('roll envelope peak N',round(r['roll_envelope_peak_n'],4))
    print('end clearances mm',*(r[x]['end_clearance_mm'] for x in ('geometry','short_rail')))
    print('installation screens',*[a['status'] for a in r['alignment']])
