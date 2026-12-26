"""Black-box force, moment closure and interface checks for guide.py."""
import itertools
import json
import math
import unittest

import guide


class GuideTests(unittest.TestCase):
    def test_balance_at_an_unrelated_origin(self):
        # Translate the origin, take explicit cross products, and include inertia.
        # Reverse signed reactions are kept: clipping them would break closure.
        for mass,xc,yc,zc,tau in [(30,30,40,160,0),(30,60,80,160,0),
                                  (15,-38,20,121,.25),(36,34,-45,144,-.25),
                                  (30,0,0,160,0)]:
            for key,p in guide.cycle(xc,yc,zc,mass,roll_nm=tau)['phases'].items():
                with self.subTest(key=key,m=mass,x=xc,y=yc):
                    forces=[
                        ((xc,yc,zc),(-mass*p['accel_m_s2'],0,-mass*9.80665)),
                        ((0,0,40),(p['drive_n'],0,0)),
                        ((0,0,57),(-p['drag_n'],0,0)),
                    ]
                    for b in p['blocks']:
                        forces.append(((b['x_mm'],b['y_mm'],57),(0,b['ry_n'],b['rz_n'])))
                    force=[0.,0.,0.]
                    torque=[1000*tau,0.,0.]
                    for (x,y,z),(i,j,k) in forces:
                        x,y,z=x-17,y+9,z-64
                        for idx,val in enumerate((i,j,k)):
                            force[idx]+=val
                        for idx,val in enumerate((y*k-z*j,z*i-x*k,x*j-y*i)):
                            torque[idx]+=val
                    for residual in force+torque:
                        self.assertAlmostEqual(residual,0,places=8)
                    # A rigid plane and four equal vertical springs must also satisfy
                    # diagonal compatibility; equilibrium alone cannot distribute load.
                    a,b,c,d=[b['rz_n'] for b in p['blocks']]
                    self.assertAlmostEqual(a+d,b+c)

    def test_centered_static_and_direction_change(self):
        center=guide.cycle(0,0)
        for p in center['phases']['rest']['blocks']:
            self.assertAlmostEqual(p['pe_n'],73.549875)
        self.assertFalse(center['reversed_vertical'])
        nominal=guide.cycle()
        self.assertTrue(nominal['reversed_vertical'])
        self.assertEqual(nominal['worst_phase'],'return_accel')
        self.assertAlmostEqual(nominal['peak_n'],181.83151190)
        self.assertAlmostEqual(nominal['reverse_min_n'],-24.01747619)
        self.assertAlmostEqual(nominal['peak_n'],guide.cycle(-30,-40)['peak_n'])
        self.assertLess(center['peak_n'],nominal['peak_n'])
        self.assertGreater(guide.cycle(60,80)['peak_n'],nominal['peak_n'])
        self.assertLess(nominal['alt_margin'],nominal['margin'])
        self.assertTrue(nominal['static_screen'])
        # Numerical rejection case only, beyond this axis' physical duty.
        self.assertFalse(guide.cycle(mass=3000)['static_screen'])

    def test_geometry_and_short_rail(self):
        g=guide.geometry()
        self.assertTrue(g['fits'])
        self.assertEqual(g['end_clearance_mm'],31.25)
        self.assertEqual(g['rail_holes_x_mm'],list(range(-360,361,60)))
        self.assertEqual(len(g['table_holes_xy_mm']),16)
        self.assertEqual(set(map(tuple,g['table_holes_xy_mm'])),
                         set(itertools.product([-90,-50,50,90],[-116.5,-63.5,63.5,116.5])))
        self.assertEqual(g['plate_counterbore_edge_mm'],8)
        short=guide.geometry(length=690,end=15)
        self.assertTrue(short['pattern_ok'])
        self.assertEqual(short['end_clearance_mm'],-13.75)
        self.assertFalse(short['fits'])
        self.assertFalse(guide.geometry(length=778)['fits'])
        self.assertFalse(guide.geometry(stroke=562.5)['fits'])
        self.assertFalse(guide.geometry(length=730,end=5)['fits'])

    def test_alignment_bounds(self):
        for p,s,u,expect in [(22,43.8,3,'inside'),(24,45,3,'review'),
                              (25,46.8,0,'inside'),(28,12,3,'review'),
                              (28.01,12,3,'outside'),(10,49.81,3,'outside')]:
            self.assertEqual(guide.alignment(p,s,u)['status'],expect)

    def test_invalid_numbers(self):
        for key in [math.nan,math.inf,-1,False]:
            with self.assertRaises(ValueError):
                guide.cycle(mass=key)
            with self.assertRaises(ValueError):
                guide.geometry(length=key)
            with self.assertRaises(ValueError):
                guide.alignment(key,0)

    def test_delivered_json(self):
        self.assertEqual(json.loads((guide.HERE/'guide.json').read_text(encoding='utf-8')),
                         guide.assess())


if __name__=='__main__':
    unittest.main()
