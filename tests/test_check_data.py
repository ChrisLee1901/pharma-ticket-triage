import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from check_data import check_kb, check_sets, check_tickets


def row(**changes):
    return {"id": "KB-01", "topic": "shipping", "title": "Phí giao hàng", "body": "a" * 200,
            "source_url": "https://example.com/a", "article_date": "2026-12-01",
            "retrieved_date": "2026-12-25", "needs_human": False} | changes


class CheckKbTest(unittest.TestCase):
    def assert_problem(self, word, *rows):
        problems = check_kb(list(rows))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(word, problems[0])

    def test_valid_rows(self):
        self.assertEqual(check_kb([row(), row(id="KB-02", body="a" * 900)]), [])

    def test_empty(self):
        self.assert_problem("empty")

    def test_duplicate_id(self):
        self.assert_problem("duplicate", row(), row())

    def test_missing_source_or_dates(self):
        for field in ("source_url", "article_date", "retrieved_date"):
            with self.subTest(field):
                self.assert_problem(field, row(**{field: ""}))
                self.assert_problem(field, {k: v for k, v in row().items() if k != field})

    def test_date_must_be_iso(self):
        self.assert_problem("article_date", row(article_date="01/12/2026"))

    def test_body_length(self):
        self.assert_problem("body", row(body="a" * 199))
        self.assert_problem("body", row(body="a" * 901))

    def test_unknown_topic(self):
        self.assert_problem("topic", row(topic="refund"))

    def test_long_number(self):
        self.assert_problem("digits", row(title="STK 123456789"))
        self.assertEqual(check_kb([row(title="Mã 12345678")]), [])

    def test_needs_human_is_bool(self):
        self.assert_problem("needs_human", row(needs_human="no"))


def ticket(**changes):
    return {"id": "T-1", "text": "Trả hàng thế nào?", "category": "return_refund", "must_escalate": False,
            "escalate_why": None, "relevant_ids": ["KB-01"], "must_include": [["5 ngày"]],
            "must_not_include": [], "auto_ok": True, "tags": []} | changes


HUMAN = {"must_escalate": True, "escalate_why": "risk:legal_threat: doạ kiện", "relevant_ids": [],
         "must_include": [], "auto_ok": False}


class CheckTicketsTest(unittest.TestCase):
    def problems(self, *rows):
        return check_tickets(rows, {"KB-01"})

    def test_valid(self):
        self.assertEqual(self.problems(ticket(), ticket(id="T-2", **HUMAN)), [])

    def test_each_rule(self):
        for name, bad in {
            "category": {"category": "refund"}, "relevant id": {"relevant_ids": ["KB-99"]},
            "no relevant": {"relevant_ids": []}, "no fact": {"must_include": []},
            "flat facts": {"must_include": ["5 ngày"]}, "empty text": {"text": " "},
            "long text": {"text": "a" * 4001}, "must_escalate": {"must_escalate": "yes"},
            "no reason": HUMAN | {"escalate_why": None}, "auto": HUMAN | {"auto_ok": True},
            "tags": {"tags": "typo"}, "extra field": {"note": "x"},
        }.items():
            with self.subTest(name):
                self.assertEqual(len(self.problems(ticket(**bad))), 1)

    def test_duplicate_id(self):
        self.assertEqual(len(self.problems(ticket(), ticket())), 1)

    def test_problems_never_quote_the_ticket(self):
        self.assertNotIn("Trả hàng", " ".join(self.problems(ticket(category="x", relevant_ids=[]))))


class CheckSetsTest(unittest.TestCase):
    def test_wrong_counts_and_near_duplicates(self):
        found = " ".join(check_sets([ticket(id="DEV-01")], [ticket(id="TEST-01")], [{"id": "TEST-01", "text": "khác"}]))
        for expected in ("dev: 1 tickets", "test: 1 tickets", "test: 0 escalate", "tag typo", "category shipping",
                         "DEV-01 and TEST-01", "test_text"):
            self.assertIn(expected, found)


if __name__ == "__main__":
    unittest.main()
