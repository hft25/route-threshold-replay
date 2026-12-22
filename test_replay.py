import unittest

from replay import choose, compare, policy, ranked


class ThresholdTests(unittest.TestCase):
    def test_precedence_and_boundary(self):
        candidates = ranked([dict(name="sales", score=0.6), dict(name="help", score=0.4)])
        rules = policy({"global": 0.7, "routes": {"help": 0.4}})
        self.assertEqual(choose(candidates, rules), "help")
        self.assertEqual(choose(candidates, rules, 0), "sales")
        self.assertIsNone(choose(candidates, rules, 0.8))

    def test_calibration_does_not_rerank(self):
        order = ranked([dict(name="a", score=3, confidence=0.6),
                        dict(name="b", score=1, confidence=0.8)])
        self.assertEqual(choose(order, policy({}), 0.5), "a")
        self.assertEqual(choose(order, policy({}), 0.7), "b")

    def test_tie_and_no_scores(self):
        order = ranked([dict(name="b", score=-1), dict(name="a", score=-1)])
        self.assertEqual(choose(order, policy({})), "b")
        self.assertIsNone(choose([], policy({})))

    def test_changes(self):
        rows = [dict(id=str(i), candidates=[dict(name=name, score=score)
                                            for name, score in pairs])
                for i, pairs in enumerate([[("a", 0.6), ("b", 0.4)],
                                           [("a", 0.5)], [("b", 0.4)], []])]
        got = compare(rows, {"global": 0.5}, {"global": 0.7, "routes": {"b": 0.4}})
        self.assertEqual(got["counts"], dict(unchanged=1, rejected=1, restored=1, rerouted=1))
        self.assertEqual(got["changes"][0]["after"], "b")

    def test_invalid(self):
        a = dict(name="a", score=0.4)
        for items in ([a, a], [a, dict(name="b", score=0.3, confidence=0.9)],
                      [dict(a, score=float("nan"))], [dict(a, confidence=1.1)]):
            with self.assertRaises(ValueError):
                ranked(items)
        with self.assertRaises(ValueError):
            compare([dict(id="x", candidates=[])] * 2, {}, {})
        with self.assertRaises(ValueError):
            policy({"global": True})
