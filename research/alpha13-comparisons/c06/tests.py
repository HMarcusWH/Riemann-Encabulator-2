"""Differential checks for one finite conjunction."""
from copy import deepcopy
from fractions import Fraction
import unittest

from . import peer, window


class CommonWindow(unittest.TestCase):
    def checked(self, **kw):
        q = dict(peer.request(), **kw)
        p = peer.produce(q)
        self.assertEqual(p['root'], peer.review(q,p))
        return q,p,p['root']

    def test_strict_onset(self):
        q,p,c = self.checked()
        self.assertTrue(c['objective_met'])
        self.assertEqual((c['level'],p['scale']['K'],p['scale']['dim']), (8,300,601))
        self.assertEqual(p['energy']['events'],117)
        self.assertGreater(Fraction(c['q']),0)
        self.assertLessEqual(Fraction(c['q']),1)
        for label,request,proof in peer.controls(q,p):
            with self.subTest(label=label), self.assertRaises(ValueError):
                peer.review(request,proof)

    def test_two_successes_cannot_be_spliced(self):
        # Same coefficients. Only the selection threshold changes.
        q,p,u = self.checked(after_X=124,shift_100=-2)
        r,f,v = self.checked(shift_100=-2)
        self.assertEqual((u['C1'],u['S5_one_plus_q'],u['objective_met']), (True,False,False))
        self.assertEqual((v['C1'],v['S5_one_plus_q'],v['objective_met']), (False,True,False))
        # Pretend both came from the second window. Relabel the level too.
        forged = deepcopy(f)
        forged['pair'] = deepcopy(p['pair'])
        forged['pair']['level'] = v['level']
        forged['root']['objective_met'] = True
        with self.assertRaises(ValueError):
            peer.review(r,forged)
        with self.assertRaises(ValueError):
            peer.review(q,dict(p,green=f['green']))

    def test_scope_and_endpoints(self):
        v = self.checked(source='canonical')[2]
        self.assertIsNone(v['C1'])
        self.assertTrue(v['missing_canonical_source'])
        self.assertFalse(v['objective_met'])
        self.assertFalse(self.checked(epsilon_den=16)[2]['S5_one_plus_q'])
        self.assertEqual(self.checked(cap=5)[2]['conclusion'],'no_admissible_level_in_range')
        self.assertEqual(self.checked(n=3)[2]['level'],14)
        # A lower guarantee requires the lower endpoint, not the upper.
        q = dict(peer.request(),shift_100=-2)
        e = dict(positive=[window.GRID//100,window.GRID//10])
        self.assertFalse(peer._pair(q,dict(level=8,Y=64,K=300,dim=601),e,True)['shifted_lower'])

    def test_energy_partitions(self):
        for r in (5,8,9,10,17,28):
            self.assertEqual(window.measure(r),window.remeasure(r))
        E = window.measure(28)
        self.assertLess(E['positive'][1], E['full'][0])

    def test_synthetic_matrix(self):
        import sympy as sp
        for k in (3,5):
            n = 2*k+1
            psi = [2*i for i in range(-k,k+1)]
            a = sp.Matrix(n,n,lambda i,j: 3 if i==j else
                          sp.Rational(psi[i]-psi[j],i-j))
            self.assertEqual(a.eigenvals(),{1:n-1, 1+2*n:1})
            self.assertEqual(a,a[::-1,::-1])


if __name__ == "__main__":
    unittest.main()
