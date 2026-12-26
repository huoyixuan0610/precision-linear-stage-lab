"""Tests for plate.py; run with NumPy and SciPy installed."""
import json
import math
from unittest import TestCase, main
from xml.etree import ElementTree as ET

import numpy as np

import plate


class PlateTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report,cls.fields=plate.evaluate()

    def test_element_rigid_modes_and_energy(self):
        # Only translation and the two rigid slopes may be free.
        ke=plate.block_matrix(10,5)
        np.testing.assert_allclose(ke,ke.T,atol=1e-6)
        eig=np.linalg.eigvalsh(ke)
        self.assertLess(abs(eig[:3]).max(),1e-5)
        self.assertGreater(eig[3],1e4)
        x,y=plate.CORNERS.T
        v=np.column_stack((2+3*5*x-4*2.5*y,np.full(4,3),np.full(4,-4))).ravel()
        self.assertLess(abs(ke@v).max(),1e-5)

    def test_projected_area_and_first_moments(self):
        # A 10 mm grid intentionally does not align to the contact-patch edges.
        x,y=np.arange(-120,121,10),np.arange(-130,131,10)
        X,Y=np.meshgrid(x,y)
        for offset in (0,45):
            f=plate.fixture(x,y,offset)
            self.assertAlmostEqual(f.sum(),1.)
            self.assertAlmostEqual(X.ravel()@f,offset)
            self.assertAlmostEqual(Y.ravel()@f,0.)
        a=plate.patch(x,y,70,-90,50.5,63).sum(axis=1)
        a=np.asarray(a).ravel()
        self.assertAlmostEqual(a.sum(),50.5*63)
        self.assertAlmostEqual(X.ravel()@a,70*50.5*63)
        self.assertAlmostEqual(Y.ravel()@a,-90*50.5*63)
        # Includes physically impossible pad placement.
        with self.assertRaises(ValueError):
            plate.fixture(x,y,75)

    def test_closed_forms(self):
        self.assertLess(self.report['benchmark']['relative_error'],.001)
        self.assertLess(self.report['navier']['relative_error'],.0003)
        self.assertLess(self.report['navier']['relative_error'],
                        plate.plate_benchmark(10)['relative_error']/3)

    def test_global_reactions(self):
        rows=self.report['meshes']+self.report['sensitivity']+self.report['thickness_scan']
        for row in rows:
            for label,x in [('centered',0),('eccentric',45)]:
                s=row[label]
                # Direct load sum and three-dimensional moment about an arbitrary
                # point: the two first moments of vertical forces have opposite signs.
                self.assertAlmostEqual(sum(s['support_n']),196.133,places=6)
                q=s['force_n']
                rx,ry=s['first_moments_nmm']
                mx=ry-31*q+31*196.133
                my=-rx-19*q+(19+x)*196.133
                self.assertLess(max(abs(mx),abs(my)),1e-4)
                self.assertLess(s['max_w_residual_n'],1e-7)
                self.assertLess(s['max_rotation_residual_nmm'],1e-7)
                if not x:
                    np.testing.assert_allclose(s['support_n'],196.133/4,atol=1e-6)
                else:
                    self.assertGreater(s['support_n'][2],s['support_n'][0])
                np.testing.assert_allclose(s['support_n'][0::2],s['support_n'][1::2],atol=1e-6)

    def test_mesh_and_boundary_sensitivity(self):
        for label in ('centered','eccentric'):
            b=self.report['baseline'][label]
            self.assertLess(max(self.report['changes'][label].values()),.003)
            for key in ('sensitivity','thickness_scan'):
                low,high=self.report[key]
                self.assertGreater(low[label]['fixture_mean_um'],b['fixture_mean_um'])
                self.assertLess(high[label]['fixture_mean_um'],b['fixture_mean_um'])
        for label in ('centered','eccentric'):
            w=self.fields[label]
            np.testing.assert_allclose(w,w[::-1],atol=2e-8)
        np.testing.assert_allclose(self.fields['centered'],self.fields['centered'][:,::-1],atol=2e-8)
        self.assertGreater(self.fields['eccentric'].max(),self.fields['centered'].max())
        # All four net reactions remain positive while some areas locally unload.
        shifted=self.report['baseline']['eccentric']
        self.assertGreater(min(shifted['support_n']),0)
        self.assertLess(min(shifted['support_min_delta_um']),0)

    def test_numerical_input_checks(self):
        for bad in (math.nan,math.inf,0,-1):
            with self.assertRaises(ValueError):
                plate.solve(stiffness=bad)
            with self.assertRaises(ValueError):
                plate.block_matrix(10,5,thickness=bad)
        with self.assertRaises(ValueError):
            plate.block_matrix(10,5,nu=.5)
        with self.assertRaises(ValueError):
            plate.solve(h=7)

    def test_files(self):
        f=json.loads((plate.HERE/'plate.json').read_text(encoding='utf-8'))
        for label in ('centered','eccentric'):
            for k in ('peak_um','fixture_mean_um','fixture_bending_um'):
                self.assertAlmostEqual(f['baseline'][label][k],
                                       self.report['baseline'][label][k],places=6)
        root=ET.parse(plate.HERE/'plate.svg').getroot()
        images=root.findall('{http://www.w3.org/2000/svg}image')
        self.assertEqual(len(images),2)
        for image in images:
            self.assertTrue(image.get('{http://www.w3.org/1999/xlink}href').startswith(
                'data:image/png;base64,'))


if __name__=='__main__':
    main()
