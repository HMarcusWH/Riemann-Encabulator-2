"""Exact affine exclusion replay and adversarial controls, without an MCP producer."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_linear as linear


def document(matrix, *counts):
    m = linear.Matrix(matrix)
    return dict(format=linear.CERTIFICATE_FORMAT, kind="affine_exclusion",
                matrix_sha256=m.digest(), target_sha256=linear.sha256([[m.columns-1, "1"]]),
                certificate=dict(format=linear.AFFINE_EXCLUSION_FORMAT, through_size=len(counts),
                                 levels=[dict(size=i, visits=v, leaves=l)
                                         for i, (v, l) in enumerate(counts,1)]))


class Incidence(unittest.TestCase):
    # Neither single column spans b=(1,2), but the two together do.
    matrix = dict(rows=2, columns=3, entries=[
        [0,0,"1"], [0,1,"1"], [0,2,"-1"], [1,0,"1"], [1,1,"-1"], [1,2,"-2"]])
    target = [0,0,1]
    levels = [(0,0),(3,2)]

    def test_exact_span_and_forged_optimum(self):
        c = document(self.matrix,*self.levels)
        self.assertEqual(linear.check(c, matrix=self.matrix, target=self.target),
                         dict(excluded_through=2, visits=3, leaves=2))
        # At depth one there are no singleton rows, but more columns may help.
        forged = document(self.matrix,*self.levels,(4,1))
        with self.assertRaisesRegex(linear.Rejected, "contains a solution"):
            linear.check(forged, matrix=self.matrix, target=self.target)

    def test_receipt_binding(self):
        for key in ("size","leaves","visits"):
            for bad in (True, 1, None):
                c = document(self.matrix,*self.levels)
                c["certificate"]["levels"][1][key] = bad
                with self.assertRaises(linear.Rejected):
                    linear.check(c, matrix=self.matrix, target=self.target)
        for key,bad in (("through_size",1),("through_size",7),("format","unknown"),("extra",1)):
            c = document(self.matrix,*self.levels)
            c["certificate"][key] = bad
            with self.assertRaises(linear.Rejected):
                linear.check(c, matrix=self.matrix, target=self.target)
        c = document(self.matrix,*self.levels)
        changed = deepcopy(self.matrix)
        changed["entries"][-1][-1] = "-1"
        with self.assertRaisesRegex(linear.Rejected,"digest"):
            linear.check(c, matrix=changed, target=self.target)
        with self.assertRaisesRegex(linear.Rejected,"solution"):
            linear.check(document(changed,*self.levels), matrix=changed, target=self.target)
        for t in ([1,0,0], [1,0,1], [0,0,0], [0,0,-1]):
            c["target_sha256"] = linear.sha256(linear.sparse_text(t))
            with self.assertRaisesRegex(linear.Rejected,"final coordinate"):
                linear.check(c, matrix=self.matrix, target=t)

    def test_zero_rhs_and_ineligible_zero_columns(self):
        zero = dict(rows=1, columns=2, entries=[])
        with self.assertRaisesRegex(linear.Rejected,"solution"):
            linear.check(document(zero,(1,1)), matrix=zero, target=[0,1])
        empty = dict(zero,entries=[[0,1,"1"]])
        proof = document(empty,*[(0,0)]*6)
        self.assertEqual(linear.check(proof,matrix=empty,target=[0,1])["excluded_through"],6)

    def test_resource_limits_refuse(self):
        c = document(self.matrix,*self.levels)
        for name in ("AFFINE_CANDIDATES","AFFINE_LEAVES","EXCLUSION_VISITS"):
            with patch.object(linear,name,0), self.assertRaises(linear.Refused):
                linear.check(c,matrix=self.matrix,target=self.target)
        big = dict(rows=2,columns=3,entries=[[0,1,str(1<<256)]])
        with self.assertRaises(linear.Refused):
            linear.check(document(big),matrix=big,target=self.target)
        with self.assertRaises(linear.Refused):
            linear.check(c,matrix=dict(self.matrix,rows=1025),target=self.target)


if __name__ == "__main__":
    unittest.main()
