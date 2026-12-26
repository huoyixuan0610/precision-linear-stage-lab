"""Independent checks for AX-500. Read-only, using the standard library."""
import csv
from dataclasses import replace
import json
import math
import unittest
from selection import HERE, Design, evaluate, report


class Selection(unittest.TestCase):
    def test_trajectory_and_energy(self):
        # Independent work and energy balance. Integrate displacement and
        # reflected kinetic work on a 1 ms grid, without the torque routine.
        for dia,jshaft in [(20,9.84e-5),(25,2.408e-4)]:
            for watts,jmotor in [(400,2.7e-5),(750,9.6e-5)]:
                jrot = jshaft+jmotor+1.3e-5
                rad_per_m = 200*math.pi
                def v(i):
                    return min(i,100,2100-i)*.0025
                torques = []
                x = returned = 0.
                for i in range(2100):
                    v0,v1 = v(i),v(i+1)
                    dx = (v0+v1)*.0005
                    angle = dx*rad_per_m
                    x += dx
                    linear_work = 15*(v1*v1-v0*v0)+20*dx
                    shaft_work = linear_work/.9 if linear_work>=0 else linear_work*.9
                    shaft_work += .05*angle + .5*jrot*rad_per_m**2*(v1*v1-v0*v0)
                    torques.append(shaft_work/angle)
                    returned += max(0,-shaft_work)
                self.assertAlmostEqual(x,.5,places=11)
                r = evaluate(Design(),dia,watts)
                self.assertAlmostEqual(r['cycle_s'],5.2)
                self.assertEqual(r['rpm'],1500)
                self.assertEqual(r['thrust_n'],95)
                self.assertAlmostEqual(r['peak_nm'],max(torques),places=10)
                self.assertAlmostEqual(r['decel_nm'],min(torques),places=10)
                self.assertAlmostEqual(r['rms_nm'],math.sqrt(sum(t*t for t in torques)/2600))
                self.assertAlmostEqual(r['return_per_stop_j'],returned)
                self.assertAlmostEqual(r['kinetic_j'],.5*(30+jrot*rad_per_m**2)*.25**2)
                self.assertAlmostEqual(r['inertia_ratio'],(jrot-jmotor+30/rad_per_m**2)/jmotor)
                self.assertLess(r['return_per_stop_j'],r['kinetic_j'])

    def test_continuum_si(self):
        # Full beam relations and SI units. Catalog shortcuts round coefficients.
        for dia,root in [(20,.0171),(25,.0221)]:
            r = evaluate(Design(),dia)
            inertia = math.pi*root**4/64
            area = math.pi*root**2/4
            EI = 206e9*inertia
            buckling = .5*2*math.pi**2*EI/.6**2
            speed = .8*60*3.927**2/(2*math.pi*.7**2)*math.sqrt(EI/(7850*area))
            self.assertLess(abs(r['critical_rpm']/speed-1),.001)
            self.assertLess(abs(r['buckling_n']/buckling-1),.003)
            self.assertAlmostEqual(r['compression_n'],147e6*area)
            self.assertAlmostEqual(r['shaft_k_n_um'],206e9*area/.6*1e-6)
            self.assertEqual(r['limit_rpm'],5000)

    def test_stiffness_and_thermal_bound(self):
        r = evaluate()
        self.assertAlmostEqual(r['elastic_um'],1.204829335+1.971917928+.791666667+1.1875)
        self.assertAlmostEqual(r['thermal_um'],18.)
        self.assertAlmostEqual(evaluate(replace(Design(),mount_n_um=40))['elastic_um'],
                               r['elastic_um']+95/80)
        self.assertAlmostEqual(evaluate(replace(Design(),bearing_n_um=60))['elastic_um'],
                               r['elastic_um']+95/120)
        self.assertTrue(evaluate(replace(Design(),delta_k=-3))['pass'])
        self.assertFalse(evaluate(replace(Design(),delta_k=-4))['pass'])
        self.assertTrue(evaluate(replace(Design(),delta_k=0))['pass'])
        self.assertEqual(evaluate(replace(Design(),delta_k=0))['thermal_um'],0.)

    def test_frictionless_lossless(self):
        r = evaluate(replace(Design(),eta=1,eta_reverse=1,drag_nm=0,resistance_n=0))
        self.assertAlmostEqual(r['accel_nm'],-r['decel_nm'])
        self.assertEqual(r['cruise_nm'],0)
        self.assertAlmostEqual(r['kinetic_j'],r['return_per_stop_j'])
        self.assertAlmostEqual(r['peak_nm'],(r['load_j']+2.7e-5)*500*math.pi)

    def test_speed_span_and_direction(self):
        r = evaluate(replace(Design(),speed_mm_s=1000,accel_m_s2=2))
        self.assertEqual(r['cruise_s'],0)
        self.assertEqual(r['ramp_mm'],250)
        self.assertFalse(r['pass'])
        long = evaluate(replace(Design(),shaft_mm=1500,span_mm=1400))
        self.assertAlmostEqual(evaluate()['critical_rpm']/4,long['limit_rpm'])
        self.assertFalse(long['pass'])
        self.assertEqual(evaluate(replace(Design(),resistance_n=1200))['return_per_stop_j'],0)

    def test_wrong_inputs(self):
        for kwargs in [dict(mass_kg=float('nan')),dict(delta_k=float('inf')),
                       dict(speed_mm_s=0),dict(dwell_s=-1),dict(accel_m_s2=0),
                       dict(mass_kg=True),dict(span_mm=500),dict(eta=1.1),
                       dict(eta_reverse=0),dict(bearing_n_um='120'),dict(speed_mm_s=1200)]:
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                evaluate(replace(Design(),**kwargs))

    def test_rejections(self):
        data = report()
        self.assertEqual([r['id'] for r in data['cases']],['20-400','20-750','25-400','25-750'])
        self.assertTrue(all(r['pass'] for r in data['cases']))
        self.assertEqual(len(data['rejects']),4)
        for row,issue in zip(data['rejects'],['转速上限','循环等效转矩','建议惯量比','热伸长']):
            self.assertFalse(row['pass'])
            self.assertIn(issue,' '.join(row['reasons']))
        jam = data['rejects'][1]
        self.assertLess(jam['peak_nm'],jam['motor_peak_nm'])
        self.assertGreater(jam['rms_nm'],jam['rated_nm'])
        severe = evaluate(replace(Design(),resistance_n=1800))
        self.assertLess(severe['peak_nm'],severe['motor_peak_nm'])
        self.assertIn('联轴器',' '.join(severe['reasons']))
        self.assertIn('限扭',data['cases'][0]['coupling_note'])
        self.assertTrue(all(c['coupling_rating_nm'] is None for c in data['cases'][1:]))
        extreme = evaluate(replace(Design(),resistance_n=40000))
        for key in ['屈曲','压应力','静安全','瞬时转矩']:
            self.assertIn(key,' '.join(extreme['reasons']))

    def test_sensitivity(self):
        out = report()['sensitivity']
        self.assertAlmostEqual(out['stepped_j'],8.721545734114e-5,places=12)
        self.assertAlmostEqual(out['stepped_peak_nm'],.41782646)
        self.assertAlmostEqual(out['extra_journal_um'],.00812175)
        self.assertAlmostEqual(out['coupling_equivalent_um'],.26652031)
        self.assertLess(out['mount_hard_um'],out['mount_soft_um'])
        self.assertGreater(out['drag_rms_nm'],evaluate()['rms_nm'])

    def test_exports(self):
        data = report()
        saved = json.loads((HERE/'selection.json').read_text(encoding='utf-8'))
        self.assertEqual(saved,data)
        with (HERE/'选型对比.csv').open(encoding='utf-8-sig',newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),8)
        for row,v in zip(rows,data['cases']+data['rejects']):
            self.assertEqual(row['丝杠'],v['screw'])
            self.assertEqual(row['电机'],v['motor'])
            self.assertAlmostEqual(float(row['等效_Nm']),v['rms_nm'],delta=5.001e-7)
            self.assertEqual(row['初筛结论']=='限定项通过',v['pass'])


if __name__=='__main__':
    unittest.main()
