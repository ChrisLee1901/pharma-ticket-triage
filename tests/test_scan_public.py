import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from scan_public import scan


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def scan(self, *paths):
        return scan(paths, root=self.root)

    def test_clean_file(self):
        self.assertEqual(self.scan(self.write("kb/a.md", "Gọi 1800 2038, a@example.com")), [])

    def test_google_key(self):
        self.assertEqual(len(self.scan(self.write("a.py", "k='AIza" + "x" * 35 + "'"))), 1)

    def test_env_value_is_reported_without_printing_it(self):
        self.write(".env", "GEMINI_API_KEY=supersecret1\nHASH='quoted$ecret'\nSHORT=abc\n")
        found = self.scan(self.write("a.md", "supersecret1"), self.write("b.md", "quoted$ecret abc"))
        self.assertEqual(len(found), 2)
        self.assertNotIn("supersecret1", " ".join(found))

    def test_long_digits_only_in_content_folders(self):
        self.assertEqual(len(self.scan(self.write("data/a.jsonl", "stk 0123456789"))), 1)
        self.assertEqual(self.scan(self.write("n8n/a.json", "0123456789")), [])

    def test_email(self):
        self.assertEqual(len(self.scan(self.write("README.md", "me@" + "gmail.com"))), 1)


if __name__ == "__main__":
    unittest.main()
