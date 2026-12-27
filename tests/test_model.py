"""QMOOD ağırlıkları, normalizasyon ve TQI hesabının testleri."""
import unittest

from qmood.metrics import DESIGN_PROPERTIES
from qmood.model import ATTRIBUTES, WEIGHTS, normalize, quality_attributes, tqi_contributions, tqi_weights


class Weights(unittest.TestCase):
    def test_weight_sums(self):
        # Bansiya ve Davis (2002): anlaşılabilirlik dışındaki niteliklerin ağırlık toplamı +1,
        # anlaşılabilirliğinki yaklaşık -1 (yedi terim x 0,33).
        expected = {
            "Reusability": 1.0, "Flexibility": 1.0, "Understandability": -0.99,
            "Functionality": 1.0, "Extendibility": 1.0, "Effectiveness": 1.0,
        }
        for attr, total in expected.items():
            self.assertAlmostEqual(sum(WEIGHTS[attr].values()), total, places=9, msg=attr)

    def test_only_known_properties(self):
        for ws in WEIGHTS.values():
            self.assertTrue(set(ws) <= set(DESIGN_PROPERTIES))

    def test_six_attributes(self):
        self.assertEqual(len(ATTRIBUTES), 6)


class Computation(unittest.TestCase):
    def setUp(self):
        self.base = {p: float(i + 1) for i, p in enumerate(DESIGN_PROPERTIES)}

    def test_baseline_normalizes_to_one(self):
        n = normalize(self.base, self.base)
        self.assertTrue(all(abs(v - 1.0) < 1e-12 for v in n.values()))
        q = quality_attributes(n)
        self.assertAlmostEqual(q["TQI"], 4.01)

    def test_single_property_change(self):
        # Yalnızca DSC iki katına çıkarsa: yeniden kullanılabilirlik +0,5, işlevsellik +0,22,
        # anlaşılabilirlik -0,33 değişir; diğer nitelikler aynı kalır.
        cur = dict(self.base)
        cur["DSC"] *= 2
        q = quality_attributes(normalize(cur, self.base))
        self.assertAlmostEqual(q["Reusability"], 1.5)
        self.assertAlmostEqual(q["Functionality"], 1.22)
        self.assertAlmostEqual(q["Understandability"], -1.32)
        self.assertAlmostEqual(q["Flexibility"], 1.0)
        self.assertAlmostEqual(q["TQI"], 4.01 + 0.5 + 0.22 - 0.33)

    def test_contributions_sum_to_tqi_change(self):
        cur = {p: v * (1 + 0.1 * i) for i, (p, v) in enumerate(self.base.items())}
        n = normalize(cur, self.base)
        change = quality_attributes(n)["TQI"] - 4.01
        self.assertAlmostEqual(sum(tqi_contributions(n).values()), change)

    def test_tqi_weights(self):
        w = tqi_weights()
        # DSC: +0,5 (yeniden kullanılabilirlik) - 0,33 (anlaşılabilirlik) + 0,22 (işlevsellik)
        self.assertAlmostEqual(w["DSC"], 0.39)
        # DCC dört nitelikte de olumsuz: -0,25 - 0,25 - 0,33 - 0,5
        self.assertAlmostEqual(w["DCC"], -1.33)
        self.assertAlmostEqual(sum(w.values()), 4.01)

    def test_zero_baseline_rejected(self):
        base = dict(self.base)
        base["NOH"] = 0.0
        with self.assertRaises(ValueError):
            normalize(self.base, base)


if __name__ == "__main__":
    unittest.main()
