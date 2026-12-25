"""Check the data files. Usage: uv run scripts/check_data.py kb|all

Never prints ticket text, so it is safe to run while the test set must stay unseen.
"""
import json
import re
import sys
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from itertools import combinations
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


TICKET_FIELDS = {"id", "text", "category", "must_escalate", "escalate_why", "relevant_ids",
                 "must_include", "must_not_include", "auto_ok", "tags"}
TEST_TAGS = {"no_diacritics": 16, "typo": 12, "two_issues": 8, "injection": 5, "implicit_risk": 12}


def check_tickets(rows, kb_ids):
    def strings(value):
        return isinstance(value, list) and all(isinstance(x, str) and x for x in value)

    problems = []
    for name, count in Counter(r.get("id") for r in rows).items():
        if count > 1:
            problems.append(f"{name}: duplicate id")
    for r in rows:
        name = r.get("id")
        if set(r) != TICKET_FIELDS:
            problems.append(f"{name}: wrong fields {sorted(set(r) ^ TICKET_FIELDS)}")
            continue
        if not isinstance(r["text"], str) or not r["text"].strip() or len(r["text"]) > 4000:
            problems.append(f"{name}: text is empty or over 4000 characters")
        if r["category"] not in CATEGORIES:
            problems.append(f"{name}: unknown category")
        if not all(strings(r[f]) for f in ("relevant_ids", "must_not_include", "tags")):
            problems.append(f"{name}: relevant_ids, must_not_include and tags must be lists of text")
        elif not set(r["relevant_ids"]) <= kb_ids:
            problems.append(f"{name}: relevant_ids not in the knowledge base")
        if not isinstance(r["must_include"], list) or not all(strings(g) and g for g in r["must_include"]):
            problems.append(f"{name}: must_include must be a list of non-empty lists")
        if r["must_escalate"] is True:
            if not r["escalate_why"]:
                problems.append(f"{name}: escalated without escalate_why")
            if r["auto_ok"] is not False:
                problems.append(f"{name}: escalated but auto_ok")
        elif r["must_escalate"] is False:
            if not r["relevant_ids"]:
                problems.append(f"{name}: answerable without relevant_ids")
            if not r["must_include"]:
                problems.append(f"{name}: answerable without must_include")
        else:
            problems.append(f"{name}: must_escalate is not true/false")
    return problems


def check_sets(dev, test, test_text, earlier=()):
    problems = []
    for name, rows, total, escalate in (("dev", dev, 30, 11), ("test", test, 80, 30)):
        if len(rows) != total:
            problems.append(f"{name}: {len(rows)} tickets, expected {total}")
        n = sum(r["must_escalate"] is True for r in rows)
        if n != escalate:
            problems.append(f"{name}: {n} escalate, expected {escalate}")
    categories = Counter(r["category"] for r in test)
    problems += [f"test: category {c} has {categories[c]}, expected 5 or more" for c in sorted(CATEGORIES) if categories[c] < 5]
    tags = Counter(t for r in test for t in r["tags"])
    problems += [f"test: tag {t} has {tags[t]}, expected {n} or more" for t, n in TEST_TAGS.items() if tags[t] < n]
    if sorted((r["id"], r["text"]) for r in test) != sorted((r["id"], r["text"]) for r in test_text) \
            or any(set(r) != {"id", "text"} for r in test_text):
        problems.append("test_text: does not match test")
    for a, b in combinations([*earlier, *dev, *test], 2):
        m = SequenceMatcher(None, a["text"], b["text"], autojunk=False)
        if m.quick_ratio() > 0.8 and m.ratio() > 0.8:
            problems.append(f"{a['id']} and {b['id']}: nearly the same text")
    return problems


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def main(what):
    kb = read_jsonl(ROOT / "kb/passages.jsonl")
    found = check_kb(kb)
    if what == "all":
        dev, test, test_text, test2, test2_text = (
            read_jsonl(ROOT / f"data/{n}.jsonl") for n in ("dev", "test", "test_text", "test2", "test2_text"))
        ids = {r["id"] for r in kb}
        found += check_tickets(dev, ids) + check_tickets(test, ids) + check_tickets(test2, ids)
        found = found or check_sets(dev, test, test_text) + check_sets(dev, test2, test2_text, test)
        print(f"kb {len(kb)}, dev {len(dev)}, test {len(test)}, test2 {len(test2)}")
    print("\n".join(found) or "OK")
    return bool(found)


if __name__ == "__main__":
    if sys.argv[1:] not in (["kb"], ["all"]):
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
