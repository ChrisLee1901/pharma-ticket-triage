"""Needs the running database, spends no Gemini calls: uv run tests/integration/test_search.py"""
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def search(text):
    sql = (ROOT / "db/search.sql").read_text("utf-8")
    script = f"PREPARE s(text) AS {sql};\nEXECUTE s('" + text.replace("'", "''") + "');"
    out = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "sh", "-c",
                          "psql -U $POSTGRES_USER -d app -v ON_ERROR_STOP=1 -qAt"],
                         cwd=ROOT, input=script, capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    return [line.split("|")[0] for line in out.stdout.splitlines()]


class SearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = [json.loads(x) for x in (ROOT / "kb/passages.jsonl").read_text("utf-8").splitlines()]
        cls.returns = {r["id"] for r in rows if r["topic"] == "return_refund"}

    def test_diacritics_do_not_matter(self):
        found = search("trả hàng trong bao lâu")
        self.assertEqual(len(found), 3)
        self.assertEqual(found, search("tra hang trong bao lau"))

    def test_return_question_finds_a_return_passage(self):
        self.assertTrue(self.returns & set(search("tra hang trong bao lau")))

    def test_odd_input_is_harmless(self):
        self.assertEqual(search(""), [])
        for text in ("'; DROP TABLE kb_passages; --", "& | ! <-> :*", "🙂"):
            search(text)
        self.assertEqual(len(search("trả hàng")), 3)


if __name__ == "__main__":
    unittest.main()
