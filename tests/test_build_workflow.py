import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from build_workflow import build


class BuildTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_inlines_code_as_valid_json(self):
        code = 'const s = "a\\n" + `đ`;\nreturn s;\n'
        (self.dir / "route.js").write_text(code, encoding="utf-8")
        out = build('{"jsCode": "__CODE:route.js__\\nreturn 1;"}', self.dir)
        self.assertEqual(json.loads(out)["jsCode"], code + "\nreturn 1;")

    def test_missing_file_is_an_error(self):
        with self.assertRaises(FileNotFoundError):
            build('{"a": "__CODE:nope.js__"}', self.dir)

    def test_build_id_changes_with_content(self):
        (self.dir / "a.js").write_text("1", encoding="utf-8")
        ids = []
        for code in ("1", "1", "2"):
            (self.dir / "a.js").write_text(code, encoding="utf-8")
            ids.append(json.loads(build('{"b": "__BUILD__", "a": "__CODE:a.js__"}', self.dir))["b"])
        self.assertEqual(ids[0], ids[1])
        self.assertNotEqual(ids[1], ids[2])


if __name__ == "__main__":
    unittest.main()
