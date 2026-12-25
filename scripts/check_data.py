"""Check the data files. Usage: uv run scripts/check_data.py kb"""
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {"account", "product", "order", "return_refund", "promotion", "payment_invoice",
              "consignment", "shipping", "other"}


def is_iso_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def check_kb(rows):
    problems = [] if rows else ["knowledge base is empty"]
    seen = set()
    for no, r in enumerate(rows, 1):
        name = r.get("id") or f"row {no}"
        if not r.get("id"):
            problems.append(f"{name}: missing id")
        if name in seen:
            problems.append(f"{name}: duplicate id")
        seen.add(name)
        for field in ("title", "source_url"):
            if not r.get(field):
                problems.append(f"{name}: missing {field}")
        for field in ("article_date", "retrieved_date"):
            if not is_iso_date(r.get(field)):
                problems.append(f"{name}: {field} is not YYYY-MM-DD")
        if not 200 <= len(r.get("body") or "") <= 900:
            problems.append(f"{name}: body is not 200-900 characters")
        if r.get("topic") not in CATEGORIES:
            problems.append(f"{name}: unknown topic {r.get('topic')!r}")
        if not isinstance(r.get("needs_human"), bool):
            problems.append(f"{name}: needs_human is not true/false")
        if re.search(r"\d{9,}", json.dumps(r, ensure_ascii=False)):
            problems.append(f"{name}: 9 or more digits in a row")
    return problems


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


if __name__ == "__main__":
    if sys.argv[1:] != ["kb"]:
        sys.exit(__doc__)
    found = check_kb(read_jsonl(ROOT / "kb" / "passages.jsonl"))
    print("\n".join(found) or "OK")
    sys.exit(bool(found))
