import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from check_data import check_kb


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


if __name__ == "__main__":
    unittest.main()
