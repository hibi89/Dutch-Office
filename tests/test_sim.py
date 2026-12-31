import unittest
import numpy as np
from experiments.simulate import rent_due, simulate


class TestModel(unittest.TestCase):
    def test_prices(self):
        n = np.array([0, 13, 14, 15, 16, 19, 20])
        np.testing.assert_array_equal(rent_due(n, False), [0,3900,4200,4500,4000,4750,4000])
        np.testing.assert_array_equal(rent_due(n, True), n * 200)
        for bad in [-1, .1, 21]:
            with self.assertRaises(ValueError):
                rent_due(bad, False)

    def test_replay(self):
        a = simulate(2, .1, 100)
        np.testing.assert_array_equal(a, simulate(2, .1, 100))
        self.assertEqual(a.shape, (3, 7))
        self.assertEqual(a[2, 1], 0)
        self.assertTrue(np.all(a[:, 0] <= 20))
        self.assertTrue(np.all(a >= 0))

    def test_empty_pipeline(self):
        a = simulate(0, 0, 100)
        self.assertTrue(np.all(a[:, 0] <= 16))
        self.assertTrue(np.all(a[:, 3] == 0))
        with self.assertRaises(ValueError):
            simulate(1, -1)
