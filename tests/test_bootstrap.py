import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from bootstrap import ensure_env

FAKE_HASH = "$2b$10$abc"


class EnsureEnvTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / ".env"

    def ensure(self):
        return ensure_env(self.path, hash_password=lambda _: FAKE_HASH)

    def test_generates_missing_and_keeps_existing(self):
        self.path.write_text("GEMINI_API_KEY=k1\nPOSTGRES_PASSWORD=mine", encoding="utf-8")
        env = self.ensure()
        self.assertEqual((env["GEMINI_API_KEY"], env["POSTGRES_PASSWORD"]), ("k1", "mine"))
        for name in ("POSTGRES_USER", "N8N_ENCRYPTION_KEY", "N8N_OWNER_PASSWORD"):
            self.assertTrue(env[name])
        self.assertIn("GEMINI_API_KEY=k1\n", self.path.read_text("utf-8"))

    def test_second_run_changes_nothing(self):
        self.path.write_text("GEMINI_API_KEY=k1\n", encoding="utf-8")
        first, text = self.ensure(), self.path.read_text("utf-8")
        self.assertEqual(self.ensure(), first)
        self.assertEqual(self.path.read_text("utf-8"), text)

    def test_hash_is_single_quoted_in_file_but_not_in_result(self):
        self.path.write_text("GEMINI_API_KEY=k1\n", encoding="utf-8")
        self.assertEqual(self.ensure()["N8N_OWNER_PASSWORD_HASH"], FAKE_HASH)
        self.assertIn(f"N8N_OWNER_PASSWORD_HASH='{FAKE_HASH}'", self.path.read_text("utf-8"))

    def test_missing_key_exits_with_file_and_line(self):
        for text in (None, "GEMINI_API_KEY=\n"):
            if text is not None:
                self.path.write_text(text, encoding="utf-8")
            with self.assertRaises(SystemExit) as e:
                self.ensure()
            self.assertIn(str(self.path), str(e.exception))
            self.assertIn("GEMINI_API_KEY=", str(e.exception))


if __name__ == "__main__":
    unittest.main()
