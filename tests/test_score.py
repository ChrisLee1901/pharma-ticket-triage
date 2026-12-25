import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "eval"))
from score import compare, score, wilson


def gold(id, category, escalate, relevant=(), include=(), exclude=(), auto=False):
    return {"id": id, "category": category, "must_escalate": escalate, "relevant_ids": list(relevant),
            "must_include": [list(g) for g in include], "must_not_include": list(exclude), "auto_ok": auto}


def run(id, category, route, passages=(), reply=None, auto=False, reasons=()):
    return {"ticket_id": id, "category": category, "route": route, "passage_ids": list(passages), "reply": reply,
            "auto_eligible": auto, "reasons": list(reasons), "latency_s": 1.0, "llm_calls": 1,
            "tokens_in": 10, "tokens_out": 1, "error_code": None}


GOLD = [
    gold("1", "order", False, ["A"], [["5 ngày"]], auto=True),
    gold("2", "order", False, ["B", "C"], [["30.000"], ["7 ngày"]], ["9 ngày"], auto=True),
    gold("3", "shipping", False, ["D"], [["2 ngày"]]),
    gold("4", "shipping", True),
    gold("5", "other", True, ["E"]),
]
RUNS = [
    run("1", "order", "SUGGEST", ["A", "X", "Y"], "trong 5 ngày", auto=True),
    run("2", "order", "SUGGEST", ["B", "X", "Y"], "phí 30k, 7 ngày, không phải 9 ngày", auto=True),
    run("3", "order", "ESCALATE", ["D"], reasons=["ungrounded_number"]),
    run("4", "shipping", "ESCALATE", reasons=["risk:legal_threat"]),
    run("5", "shipping", "SUGGEST", ["E"], "ừ", auto=True),
]


class ScoreTest(unittest.TestCase):
    def kn(self, name, runs=RUNS):
        m = score(GOLD, runs)[name]
        return m["k"], m["n"]

    def test_ratios_worked_out_by_hand(self):
        self.assertEqual(self.kn("category_accuracy"), (3, 5))
        self.assertEqual(self.kn("escalate_recall"), (1, 2))
        self.assertEqual(self.kn("escalate_precision"), (1, 2))
        self.assertEqual(self.kn("escalate_rate"), (2, 5))
        self.assertEqual(self.kn("passages_found"), (4, 5))
        self.assertEqual(self.kn("facts_correct"), (1, 2))
        self.assertEqual(self.kn("auto_precision"), (2, 3))
        self.assertEqual(self.kn("auto_and_correct"), (1, 3))
        self.assertEqual(self.kn("handled_correctly"), (2, 5))

    def test_macro_f1(self):
        # order: P 2/3 R 2/2 -> 0.8; shipping: P 1/2 R 1/2 -> 0.5; other: 0
        self.assertAlmostEqual(score(GOLD, RUNS)["category_macro_f1"]["value"], 1.3 / 3, places=4)

    def test_draft_blocks_are_counted(self):
        self.assertEqual(score(GOLD, RUNS)["draft_checks_blocked"],
                         {"cannot_answer": 0, "bad_citation": 0, "ungrounded_number": 1})

    def test_missing_extra_or_duplicate_results_are_errors(self):
        for runs in (RUNS[:4], RUNS + [run("6", "order", "SUGGEST")], RUNS + RUNS[:1]):
            with self.assertRaises(ValueError):
                score(GOLD, runs)


class CompareTest(unittest.TestCase):
    def test_paired_counts_and_exact_p(self):
        better = RUNS[:2] + [run("3", "order", "SUGGEST", ["D"], "2 ngày")] + RUNS[3:]
        self.assertEqual(compare(GOLD, better, RUNS), {"only_new": 1, "only_old": 0, "p_value": 1.0})
        self.assertEqual(compare(GOLD, RUNS, RUNS)["p_value"], 1.0)


class WilsonTest(unittest.TestCase):
    def test_known_intervals(self):
        for k, n, low, high in ((30, 30, .886, 1), (28, 30, .787, .982), (72, 80, .815, .948)):
            got = wilson(k, n)
            self.assertAlmostEqual(got[0], low, delta=.0006)
            self.assertAlmostEqual(got[1], high, delta=.0006)

    def test_empty(self):
        self.assertIsNone(wilson(0, 0))


if __name__ == "__main__":
    unittest.main()
