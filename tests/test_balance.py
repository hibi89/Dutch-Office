import unittest
import numpy as np
from experiments.balance.search import evaluate, offers, FEES, TRAIN, TEST, wilson


class Balance(unittest.TestCase):
    def setUp(self):
        self.full = np.array([[480, 480*24.5, 480*24.5, 24, 1, 48, 44, 24]],float)

    def test_joint_and_edges(self):
        self.assertEqual(evaluate(self.full,26)['joint_pct'],100)
        for index, value in [(1,480*24.51),(2,24*400),(3,25),(4,1.01),(5,49)]:
            x=self.full.copy()
            x[0,index]=value
            self.assertEqual(evaluate(x,26)['joint_pct'],0)
        self.assertEqual(evaluate(np.zeros_like(self.full),26)['joint_pct'],0)

    def test_fee_transfer(self):
        a,b=[evaluate(self.full,f) for f in (26,29)]
        self.assertEqual(a['owner']-b['owner'],3)
        self.assertEqual(b['platform']-a['platform'],3)
        self.assertEqual(a['price'],b['price'])

    def test_grid_and_bounds(self):
        self.assertEqual(len(set(offers()))*len(FEES),1008)
        self.assertLess(TRAIN+100000,TEST)
        lo,hi=wilson(.5,30000)
        self.assertTrue(49<lo<50<hi<51)
