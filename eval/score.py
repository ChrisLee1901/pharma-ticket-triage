"""Turn results/raw/*.jsonl into results/summary.json and results/report.md: uv run eval/score.py"""
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

from baseline import classify
from facts import contains
from run_eval import read_jsonl

ROOT = Path(__file__).resolve().parents[1]
MODEL = "gemini-3.5-flash-lite"
TAG, NEW, OLD = "eval-freeze-2", "test2-v7", "test2-v4"
DRAFT_CHECKS = ("cannot_answer", "bad_citation", "ungrounded_number")


def wilson(k, n, z=1.959964):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    middle = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, middle - half), 4), round(min(1, middle + half), 4)]


def ratio(k, n):
    return {"k": k, "n": n, "value": round(k / n, 4) if n else None, "ci95": wilson(k, n)}


def percentile(values, q):
    values = sorted(values)
    return round(values[max(0, math.ceil(q * len(values)) - 1)], 2) if values else None


def states_the_facts(ticket, reply):
    return all(contains(reply, group) for group in ticket["must_include"]) and not any(
        contains(reply, [wrong]) for wrong in ticket["must_not_include"])


def handled(ticket, run):
    """The one number to improve: a person gets the ticket when needed, otherwise the draft states the facts."""
    if ticket["must_escalate"]:
        return run["route"] == "ESCALATE"
    return run["route"] == "SUGGEST" and states_the_facts(ticket, run.get("reply") or "")


def compare(gold, new, old):
    """Same tickets, two systems: exact McNemar test on the tickets only one of them handled correctly."""
    pairs = [(handled(t, a), handled(t, b)) for (t, a), (_, b) in zip(pair_up(gold, new), pair_up(gold, old))]
    only_new, only_old = pairs.count((True, False)), pairs.count((False, True))
    n = only_new + only_old
    tail = sum(math.comb(n, k) for k in range(min(only_new, only_old) + 1)) / 2 ** n
    return {"only_new": only_new, "only_old": only_old, "p_value": round(min(1.0, 2 * tail), 4)}


def pair_up(gold, runs):
    ids = [r["ticket_id"] for r in runs]
    if sorted(ids) != sorted(t["id"] for t in gold):
        wrong = set(ids) ^ {t["id"] for t in gold} or {i for i, c in Counter(ids).items() if c > 1}
        raise ValueError(f"results and tickets do not match: {sorted(wrong)}")
    by_id = {r["ticket_id"]: r for r in runs}
    return [(t, by_id[t["id"]]) for t in gold]


def score(gold, runs):
    pairs = pair_up(gold, runs)
    escalated = [(t, r) for t, r in pairs if r["route"] == "ESCALATE"]
    drafted = [(t, r) for t, r in pairs if not t["must_escalate"] and r.get("reply")]
    auto = [(t, r) for t, r in pairs if r.get("auto_eligible")]
    found = sum(len(set(t["relevant_ids"]) & set(r.get("passage_ids", []))) for t, r in pairs)

    f1 = []
    for c in sorted({t["category"] for t in gold}):
        hit = sum(t["category"] == r["category"] == c for t, r in pairs)
        size = sum(t["category"] == c for t in gold) + sum(r["category"] == c for r in runs)
        f1.append(2 * hit / size)
    reasons = Counter(reason for r in runs for reason in r["reasons"])
    latency = [r["latency_s"] for r in runs if "latency_s" in r]
    return {
        "handled_correctly": ratio(sum(handled(t, r) for t, r in pairs), len(pairs)),
        "category_accuracy": ratio(sum(t["category"] == r["category"] for t, r in pairs), len(pairs)),
        "category_macro_f1": {"value": round(sum(f1) / len(f1), 4), "n": len(pairs)},
        "escalate_recall": ratio(sum(t["must_escalate"] for t, _ in escalated), sum(t["must_escalate"] for t in gold)),
        "escalate_precision": ratio(sum(t["must_escalate"] for t, _ in escalated), len(escalated)),
        "escalate_rate": ratio(len(escalated), len(pairs)),
        "passages_found": ratio(found, sum(len(t["relevant_ids"]) for t in gold)),
        "facts_correct": ratio(sum(states_the_facts(t, r["reply"]) for t, r in drafted), len(drafted)),
        "auto_precision": ratio(sum(t["auto_ok"] for t, _ in auto), len(auto)),
        "auto_and_correct": ratio(sum(t["auto_ok"] and states_the_facts(t, r["reply"]) for t, r in auto), len(auto)),
        "draft_checks_blocked": {name: reasons[name] for name in DRAFT_CHECKS},
        "llm_errors": reasons["llm_error"],
        "latency_s": {"p50": percentile(latency, .5), "p95": percentile(latency, .95), "n": len(latency)},
        "tokens_per_ticket": {k: round(sum(r.get(k) or 0 for r in runs) / len(runs), 1) for k in ("tokens_in", "tokens_out")},
        "llm_calls": sum(r.get("llm_calls") or 0 for r in runs),
    }


def show(metric):
    if metric["value"] is None:
        return "n/a"
    if "ci95" not in metric:
        return f"{metric['value']:.3f}"
    low, high = metric["ci95"]
    return f"{metric['value']:.1%} ({metric['k']}/{metric['n']}, 95% CI {low:.1%}-{high:.1%})"


ROWS = [
    ("Tickets handled correctly", "handled_correctly"),
    ("Category accuracy", "category_accuracy"), ("Category macro-F1", "category_macro_f1"),
    ("Escalation recall", "escalate_recall"), ("Escalation precision", "escalate_precision"),
    ("Escalation rate", "escalate_rate"), ("Needed policy passages given to the draft step (n = passages)", "passages_found"),
    ("Drafts with the right policy facts", "facts_correct"), ("Auto-eligible: ticket safe to automate", "auto_precision"),
    ("Auto-eligible: ticket safe and draft correct", "auto_and_correct"),
]


def table(columns):
    lines = ["| Metric | " + " | ".join(columns) + " |", "|---" * (len(columns) + 1) + "|"]
    return "\n".join(lines + [f"| {label} | " + " | ".join(show(m[key]) for m in columns.values()) + " |" for label, key in ROWS])


def main():
    raw = {p.stem: read_jsonl(p) for p in sorted((ROOT / "results/raw").glob("*.jsonl"))}
    dev, first, test = (read_jsonl(ROOT / f"data/{name}.jsonl") for name in ("dev", "test", "test2"))
    # The tag marks the state that was measured, so rebuilding the report later changes nothing
    frozen = subprocess.run(["git", "log", "-1", "--format=%cs %h", TAG], cwd=ROOT, capture_output=True, text=True, check=True)
    measured, commit = frozen.stdout.split()
    new, old = raw[NEW], raw[OLD]
    # The daily quota can stop the v4 run halfway: compare on the tickets it has answered
    done = {r["ticket_id"] for r in old}
    shared = [t for t in test if t["id"] in done]
    new_shared = [r for r in new if r["ticket_id"] in done]
    base = [{"ticket_id": t["id"], **classify(t["text"])} for t in test]
    summary = {
        "date": measured, "model": MODEL, "commit": commit,
        "labelled_by": "Claude Opus (synthetic tickets, blind second labelling by a separate context, no human check)",
        "graded_by": "Claude Opus (separate context, no human check)",
        "prompt": new[0]["prompt_version"],
        "test": score(test, new), "previous": score(shared, old),
        "test_on_shared": score(shared, new_shared), "comparison": {"n": len(shared), **compare(shared, new_shared, old)},
        "baseline": {k: v for k, v in score(test, base).items()
                     if k in ("category_accuracy", "category_macro_f1", "escalate_recall", "escalate_precision", "escalate_rate")},
        "first_test": score(first, raw["test"]),
        "transient_failures_retried": sum(len(r["failed_attempts"]) for r in new),
        "tickets_with_a_transient_failure": sum(bool(r["failed_attempts"]) for r in new),
        "dev": {tag: score(dev, runs) for tag, runs in raw.items() if tag.startswith("dev-v")},
        "dev_first_test": {tag: score(first, runs) for tag, runs in raw.items() if tag.startswith("dev-old-test-")},
    }
    m, blank = summary["test"], {key: {"value": None} for _, key in ROWS}
    c = summary["comparison"]
    report = ["# Evaluation report", "", f"Measured on {measured} at commit `{commit}` (tag `{TAG}`), generated by `eval/score.py`. Model: `{MODEL}`. "
              "Tickets are synthetic; tickets, labels and draft grades come from Claude Opus, not from people.",
              "", "## Second held-out test (80 new tickets)", "",
              table({"v7": m, "Keyword baseline": blank | summary["baseline"]}),
              "", f"### v7 against v4 (release v1.0.0) on the same {c['n']} tickets", "",
              table({"v7": summary["test_on_shared"], "v4": summary["previous"]}), "",
              f"v7 alone handled {c['only_new']} correctly, v4 alone {c['only_old']} (exact McNemar p = {c['p_value']}).",
              "", f"Latency p50 {m['latency_s']['p50']} s, p95 {m['latency_s']['p95']} s. "
              f"Average tokens per ticket: {m['tokens_per_ticket']['tokens_in']} in, {m['tokens_per_ticket']['tokens_out']} out. "
              f"Transient Gemini failures retried: {summary['transient_failures_retried']}.",
              "", "Drafts stopped by a check: " + ", ".join(f"`{k}` {v}" for k, v in m["draft_checks_blocked"].items()) + "."]

    pairs = pair_up(test, new)
    names = sorted({t["category"] for t in test})
    report += ["", "### Categories (rows: label, columns: predicted)", "", "| | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
    for name in names:
        row = Counter(r["category"] for t, r in pairs if t["category"] == name)
        report.append(f"| **{name}** | " + " | ".join(str(row[c] or "") for c in names) + " |")
    missed = [(t, r) for t, r in pairs if t["must_escalate"] and r["route"] != "ESCALATE"]
    report += ["", f"### Missed escalations ({len(missed)})", ""]
    report += [f"- `{t['id']}`: {t['text']}\n  - Why a person was needed: {t['escalate_why']}" for t, _ in missed] or ["None."]
    needless = [(t, r) for t, r in pairs if not t["must_escalate"] and r["route"] == "ESCALATE"]
    report += ["", f"### Escalated without need ({len(needless)})", ""]
    report += [f"- `{t['id']}`: {', '.join(r['reasons'])}" for t, r in needless] or ["None."]
    wrong = [t["id"] for t, r in pairs if not t["must_escalate"] and r["reply"] and not states_the_facts(t, r["reply"])]
    report += ["", f"### Drafts missing or contradicting a policy fact ({len(wrong)})", "", ", ".join(f"`{i}`" for i in wrong) or "None."]

    if "rep1-v7" in raw and "rep2-v7" in raw:
        by_id = {r["ticket_id"]: r for r in new}
        trios = [(by_id[a["ticket_id"]], a, b) for a in raw["rep1-v7"] for b in raw["rep2-v7"] if a["ticket_id"] == b["ticket_id"]]
        summary["stability"] = {f"same_{f}": ratio(sum(len({r[f] for r in trio}) == 1 for trio in trios), len(trios))
                                for f in ("route", "category")}
        report += ["", "## Stability over 3 runs", "", f"- Same route: {show(summary['stability']['same_route'])}",
                   f"- Same category: {show(summary['stability']['same_category'])}"]

    grades = read_jsonl(ROOT / "results/draft_grades.jsonl")
    if grades:
        count = Counter(g["grade"] for g in grades)
        summary["draft_grades"] = {g: ratio(count[g], len(grades)) for g in ("accept", "edit", "reject")}
        report += ["", "## Draft quality", "", f"{len(grades)} drafts graded by Claude Opus against `eval/RUBRIC.md`, without seeing labels or prompt version.", ""]
        report += [f"- {g}: {show(metric)}" for g, metric in summary["draft_grades"].items()]

    analysis = ROOT / "results/error_analysis.md"
    if analysis.exists():
        report += ["", analysis.read_text("utf-8").strip()]
    report += ["", "## Development runs", "", "These tickets were used to write the prompts and rules, so they say nothing about new tickets.",
               "", "30 dev tickets:", "", table(summary["dev"]),
               "", "First test set, 80 tickets, used for development after v1.0.0. Its one held-out run is the v4 column ([full v1 report](v1/report.md)):",
               "", table({"v4, held-out": summary["first_test"], **summary["dev_first_test"]})]
    (ROOT / "results/summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "results/report.md").write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")
    print("wrote results/summary.json and results/report.md")


if __name__ == "__main__":
    main()
