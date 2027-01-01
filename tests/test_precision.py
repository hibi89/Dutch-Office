import unittest

import numpy as np

from experiments.cycle import precision as p
from experiments.cycle.extension import signal_value


class Paired(unittest.TestCase):
    def test_variance_of_paired_contrast(self):
        cov = np.array([[100., 30.], [30., 200.]])
        mean = np.array([-6_100_000., 1_500_000.])
        v, checks = p.analyze(75, mean, cov)
        self.assertTrue(v["stable"])
        self.assertEqual([r["convert"] for r in checks], [0, 0, 0, 1])
        self.assertAlmostEqual(v["advantage"], .05*mean[0]+.45*mean[1]-100_000)
        self.assertAlmostEqual(v["se"]**2, .05**2*100+.45**2*200+2*.05*.45*30)
        u, _ = p.analyze(75, np.array([0., 0.]), cov)
        self.assertIsNone(u["lower"])
        self.assertEqual(u["stable"], 0)

    def test_expected_signal_and_switching_costs(self):
        moments = p.moments(2, 150)
        n, mean, cov = moments
        self.assertEqual(n, 300)
        self.assertLessEqual(mean[1]-mean[0], 9_600_000)
        self.assertGreater(mean[1]-mean[0], 0)
        self.assertGreaterEqual(np.linalg.eigvalsh(cov).min(), -.0001)
        result, _ = p.analyze(*moments)
        self.assertAlmostEqual(result["advantage"], signal_value(*mean,.5,.90)
                               -signal_value(*mean,.5,.70)-100_000, places=5)
        self.assertEqual(p.BATCHES*p.RUNS, 2_820_000)
