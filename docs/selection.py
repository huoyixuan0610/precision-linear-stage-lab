"""AX-500 component screening. Engineering assumptions and sources in 选型计算书.md.

Positive follows the current traverse. Use SI internally for drive dynamics,
N and mm for column checks, N/um for series stiffness. No live machine I/O.
"""
import csv
from dataclasses import asdict, dataclass, replace
import json
from math import isfinite, pi, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Screw:
    model: str
    diameter_mm: int
    lead_mm: float
    root_mm: float
    pitch_d_mm: float
    ca_n: float
    c0a_n: float
    k_table_n_um: float
    j_per_mm: float
    fixed: str
    supported: str


@dataclass(frozen=True)
class Motor:
    model: str
    power_w: int
    rated_nm: float
    peak_nm: float
    rotor_j: float
    ratio_limit: int
    base_rpm: int = 3000
    max_rpm: int = 6000


# THK 393E pp. 10-11, caged SDA-V only. Panasonic MINAS A6 200 V, no brake.
SCREWS = {
    20: Screw('SDA2010V-3',20,10,17.1,20.75,11600,17700,200,1.23e-7,'BK15','BF15'),
    25: Screw('SDA2510V-3',25,10,22.1,25.75,12800,22000,237,3.01e-7,'BK17','BF17'),
}
MOTORS = {
    400: Motor('MSMF042L1U2M',400,1.27,3.82,2.7e-5,30),
    750: Motor('MSMF082L1U2M',750,2.39,7.16,9.6e-5,20),
}
E_MPA = 206000
ALLOW_MPA = 147
ALPHA = 12e-6
DN = 180000
SCREW_CAP_RPM = 5000


@dataclass(frozen=True)
class Design:
    stroke_mm: float = 500
    speed_mm_s: float = 250
    accel_m_s2: float = 2.5
    mass_kg: float = 30
    dwell_s: float = 0.5
    shaft_mm: float = 800
    span_mm: float = 700
    compression_mm: float = 600
    guide_spacing_mm: float = 180
    block_spacing_mm: float = 140
    eta: float = 0.90
    eta_reverse: float = 0.90
    resistance_n: float = 20
    drag_nm: float = 0.05
    coupling_j: float = 1.3e-5  # NBK MDS-40C-12-14. Other pairs: equal-J sensitivity only.
    bearing_n_um: float = 120
    mount_n_um: float = 80
    delta_k: float = 3
    thermal_budget_um: float = 20
    static_min: float = 3  # internal screen, not a manufacturer requirement

    def validate(self):
        nonnegative = {'dwell_s','resistance_n','drag_nm','coupling_j'}
        for key,value in asdict(self).items():
            if (isinstance(value,bool) or not isinstance(value,(float,int))
                    or not isfinite(value)):
                raise ValueError('invalid number: '+key)
            if key != 'delta_k' and (value < 0 or (value == 0 and key not in nonnegative)):
                raise ValueError('out of range: '+key)
        if max(self.eta,self.eta_reverse) > 1:
            raise ValueError('efficiency cannot exceed unity')
        if not self.stroke_mm < self.compression_mm < self.span_mm < self.shaft_mm:
            raise ValueError('require stroke < loaded length < span < shaft length')


def motion(d):
    """Symmetric acceleration. Reject a requested speed unreachable in this travel."""
    d.validate()
    v = d.speed_mm_s/1000
    ta = v/d.accel_m_s2
    tc = d.stroke_mm/1000/v - ta
    if tc < -1e-12:
        raise ValueError('speed unreachable in travel, reduce it to the triangular peak')
    return ta,max(0.,tc)


def evaluate(d=Design(), diameter=20, power=400):
    """Screen individual axes only. A pass never qualifies a full machine."""
    s,m = SCREWS[diameter],MOTORS[power]
    ta,tc = motion(d)
    stroke_s = 2*ta+tc
    cycle_s = 2*(stroke_s+d.dwell_s)
    v = d.speed_mm_s/1000
    r = s.lead_mm/1000/(2*pi)  # effective radius, m per rad
    rpm = d.speed_mm_s*60/s.lead_mm
    omega = v/r
    alpha = d.accel_m_s2/r
    screw_j = s.j_per_mm*d.shaft_mm
    translation_j = d.mass_kg*r*r
    load_j = screw_j+d.coupling_j+translation_j
    inertia_ratio = load_j/m.rotor_j
    rot_j = screw_j+d.coupling_j+m.rotor_j

    def torque(a):
        f = d.resistance_n+d.mass_kg*a
        # Reverse power flow: a back-driven screw returns only part of the
        # translating load's power. Never add the translating inertia twice.
        linear_t = f*r*(1/d.eta if f>=0 else d.eta_reverse)
        return rot_j*a/r+linear_t+d.drag_nm

    t1,t2,t3 = [torque(a) for a in (d.accel_m_s2,0.,-d.accel_m_s2)]
    peak = max(abs(t1),abs(t2),abs(t3))
    rms = sqrt(2*(ta*(t1*t1+t3*t3)+tc*t2*t2)/cycle_s)
    kinetic = .5*(d.mass_kg*v*v+rot_j*omega**2)
    returned = max(0.,-t3*omega*ta/2)
    thrust = d.mass_kg*d.accel_m_s2+d.resistance_n

    # THK fixed-supported. 0.8 and 0.5 are already inside the coefficients.
    ncrit = 15.1e7*s.root_mm/d.span_mm**2
    ndn = DN/s.pitch_d_mm
    speed_limit = min(ncrit,ndn,SCREW_CAP_RPM,m.max_rpm)
    buckling = 1e5*s.root_mm**4/d.compression_mm**2
    area = pi*s.root_mm**2/4
    compression = ALLOW_MPA*area
    static_factor = s.c0a_n/thrust

    # Loaded worst-extension sensitivity, not settled final positioning error.
    shaft_k = E_MPA*area/d.compression_mm/1000
    nut_k = .8*s.k_table_n_um*(thrust/(.3*s.ca_n))**(1/3)
    series_k = 1/(1/shaft_k+1/nut_k+1/d.bearing_n_um+1/d.mount_n_um)
    elastic = thrust/series_k
    thermal = 1000*ALPHA*d.stroke_mm*d.delta_k
    coupled = diameter==20 and power==400

    gates = [
        (rpm<=speed_limit,'超出转速上限'),
        (rpm<=m.base_rpm,'超出电机额定转速，需复核扭速曲线'),
        (peak<=m.peak_nm,'瞬时转矩超限'),
        (rms<=m.rated_nm,'循环等效转矩超限'),
        (inertia_ratio<=m.ratio_limit,'超出建议惯量比'),
        (thrust<=buckling,'轴向屈曲筛查未通过'),
        (thrust<=compression,'轴向压应力超限'),
        (static_factor>=d.static_min,'螺母静安全系数不足'),
        (abs(thermal)<=d.thermal_budget_um,'热伸长超过单项预算'),
    ]
    if coupled:
        # Compare the complete motor torque against the nominal rating as a
        # conservative screen. Motor current limit and shock are not validated.
        gates.extend([(peak<=3.5,'工况峰值超过联轴器常用转矩'),
                      (rpm<=15000,'超过联轴器允许转速')])
    reasons = [name for ok,name in gates if not ok]
    return {
        'id':f'{diameter}-{power}', 'screw':s.model,'motor':m.model,
        'diameter_mm':s.diameter_mm,'power_w':m.power_w,
        'fixed':s.fixed,'supported':s.supported,'lead_mm':s.lead_mm,
        'rpm':rpm,'limit_rpm':speed_limit,'critical_rpm':ncrit,
        'dn_limit_rpm':ndn,'thrust_n':thrust,'buckling_n':buckling,
        'compression_n':compression, 'static_factor':static_factor,
        'peak_nm':peak,'rms_nm':rms,'rated_nm':m.rated_nm,'motor_peak_nm':m.peak_nm,
        'inertia_ratio':inertia_ratio,'ratio_limit':m.ratio_limit,
        'stiffness_n_um':series_k,'elastic_um':elastic,'thermal_um':thermal,
        'stroke_s':stroke_s,'cycle_s':cycle_s,'pass':not reasons,'reasons':reasons,
        'accel_s':ta,'cruise_s':tc,'ramp_mm':ta*d.speed_mm_s/2,
        'accel_nm':t1,'cruise_nm':t2,'decel_nm':t3,
        'screw_j':screw_j,'translation_j':translation_j,'load_j':load_j,
        'shaft_k_n_um':shaft_k,'nut_k_n_um':nut_k,'alpha_rad_s2':alpha,
        'accel_peak_w':t1*omega,'cruise_w':t2*omega,'brake_peak_w':t3*omega,
        'kinetic_j':kinetic,'return_per_stop_j':returned,
        'thermal_limit_k':d.thermal_budget_um/(1000*ALPHA*d.stroke_mm),
        'coupling':'MDS-40C-12-14' if coupled else '等惯量假设，需重新选型',
        'coupling_rating_nm':3.5 if coupled else None,
        'coupling_note':'电机峰值高于联轴器常用转矩，须复核限扭或升级'
                        if coupled else '非本装配选项，轴孔和夹持形式尚未选定',
    }


def sensitivity():
    """Design-specific cross-checks, not alternate qualified components."""
    base = Design()
    normal = evaluate()
    # D01 from build_cad.py. Full Ø20 rolled portion uses the catalog inertia
    # per mm. Turned journals use the solid steel estimate J = rho*pi*D^4*L/32.
    threaded_mm = 681.5
    journals = ((15,65),(12,53.5))
    if threaded_mm+sum(length for _,length in journals)!=base.shaft_mm:
        raise ValueError('D01 step lengths inconsistent with shaft length')
    j = SCREWS[20].j_per_mm*threaded_mm + sum(
        7850*pi*(diameter/1000)**4*(length/1000)/32 for diameter,length in journals)
    # The fixed bearing center at X=-350 to the first shoulder at X=-336.5
    # contributes 13.5 mm of the 15 mm journal to the loaded length.
    axial_extra = normal['thrust_n']*13.5*1000/E_MPA*4/pi*(15**-2-17.1**-2)
    return {
        'stepped_j':j,
        'stepped_peak_nm':normal['peak_nm']+(j-normal['screw_j'])*normal['alpha_rad_s2'],
        'extra_journal_um':axial_extra,
        'coupling_equivalent_um':normal['peak_nm']/2600*10000/(2*pi),
        'mount_soft_um':evaluate(replace(base,mount_n_um=40))['elastic_um'],
        'mount_hard_um':evaluate(replace(base,mount_n_um=160))['elastic_um'],
        'drag_rms_nm':evaluate(replace(base,resistance_n=80,drag_nm=.15))['rms_nm'],
    }


def report():
    base = Design()
    cases = [evaluate(base,d,p) for d in SCREWS for p in MOTORS]
    rejects = []
    for title,changes in [
        ('指令过快 900 mm/s',dict(speed_mm_s=900)),
        ('阻滞增大至 1,200 N',dict(resistance_n=1200)),
        ('移动质量增至 300 kg',dict(mass_kg=300)),
        ('均匀温差升至 8 K',dict(delta_k=8)),
    ]:
        row = evaluate(replace(base,**changes))
        rejects.append(dict(title=title,changes=changes,**row))
    return {'design':asdict(base),'cases':cases,'rejects':rejects,
            'sensitivity':sensitivity(),
            'screws':[asdict(s) for s in SCREWS.values()],
            'motors':[asdict(m) for m in MOTORS.values()]}


def main():
    data = report()
    (HERE/'selection.json').write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,
                                                   indent=2)+'\n',encoding='utf-8')
    headers = ['工况','丝杠','电机','转速_rpm','上限_rpm','推力_N','峰值_Nm','等效_Nm',
               '惯量比','串联刚度_N每μm','载荷位移_μm','热伸长_μm','初筛结论']
    fields = ('screw','motor','rpm','limit_rpm','thrust_n','peak_nm','rms_nm',
              'inertia_ratio','stiffness_n_um','elastic_um','thermal_um')
    with (HERE/'选型对比.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f)
        w.writerow(headers)
        for row in data['cases']+data['rejects']:
            conclusion = '限定项通过' if row['pass'] else '、'.join(row['reasons'])
            values = [round(row[k],6) if isinstance(row[k],float) else row[k] for k in fields]
            w.writerow([row.get('title','基准工况'),*values,conclusion])
            print(row.get('title',row['id']),conclusion)


if __name__=='__main__':
    main()
