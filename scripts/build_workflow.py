"""Inline n8n/code/*.js (and SQL) into the workflow template: __CODE:route.js__ -> file content.

__BUILD__ becomes a content hash that the webhook returns, so bootstrap can tell a new
version is live from an old one that is still answering.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLACEHOLDER = re.compile(r"__CODE:([\w./-]+)__")


def build(template: str, code_dir: Path) -> str:
    out = PLACEHOLDER.sub(
        lambda m: json.dumps((code_dir / m[1]).read_text("utf-8"), ensure_ascii=False)[1:-1], template)
    out = out.replace("__BUILD__", hashlib.sha256(out.encode()).hexdigest()[:12])
    json.loads(out)
    return out


def main():
    text = build((ROOT / "n8n/triage.template.json").read_text("utf-8"), ROOT / "n8n/code")
    target = ROOT / "n8n/workflows/triage.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"built {target.relative_to(ROOT)}")
    return text


if __name__ == "__main__":
    main()
