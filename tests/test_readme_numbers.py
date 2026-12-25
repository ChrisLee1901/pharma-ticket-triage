import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from score import ROWS, show

README = (ROOT / "README.md").read_text("utf-8")
SUMMARY = json.loads((ROOT / "results/summary.json").read_text("utf-8"))


def metrics(node):
    """Every {value, ...} in the summary, as the text score.py prints for it."""
    if isinstance(node, dict):
        if "value" in node:
            yield show(node)
        for child in node.values():
            yield from metrics(child)


class ReadmeNumbersTest(unittest.TestCase):
    def test_results_table_matches_summary(self):
        for label, key in ROWS:
            with self.subTest(label):
                baseline = SUMMARY["baseline"].get(key)
                row = f"| {label} | {show(SUMMARY['test'][key])} | {show(baseline) if baseline else 'n/a'} |"
                self.assertIn(row, README)

    def test_every_percentage_comes_from_the_summary(self):
        known = set(re.findall(r"\d+\.\d%", " ".join(metrics(SUMMARY))))
        self.assertEqual(set(re.findall(r"\d+\.\d%", README)) - known, set())

    def test_latency(self):
        latency = SUMMARY["test"]["latency_s"]
        self.assertIn(f"p50 {latency['p50']} s, p95 {latency['p95']} s", README)


if __name__ == "__main__":
    unittest.main()
