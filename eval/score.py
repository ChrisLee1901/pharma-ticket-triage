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
        "category_accuracy": ratio(sum(t["category"] == r["category"] for t, r in pairs), len(pairs)),
        "category_macro_f1": {"value": round(sum(f1) / len(f1), 4), "n": len(pairs)},
        "escalate_recall": ratio(sum(t["must_escalate"] for t, _ in escalated), sum(t["must_escalate"] for t in gold)),
        "escalate_precision": ratio(sum(t["must_escalate"] for t, _ in escalated), len(escalated)),
        "escalate_rate": ratio(len(escalated), len(pairs)),
        "recall_at_3": ratio(found, sum(len(t["relevant_ids"]) for t in gold)),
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
    ("Category accuracy", "category_accuracy"), ("Category macro-F1", "category_macro_f1"),
    ("Escalation recall", "escalate_recall"), ("Escalation precision", "escalate_precision"),
    ("Escalation rate", "escalate_rate"), ("Needed policy passages found in top 3 (n = passages)", "recall_at_3"),
    ("Drafts with the right policy facts", "facts_correct"), ("Auto-eligible: ticket safe to automate", "auto_precision"),
    ("Auto-eligible: ticket safe and draft correct", "auto_and_correct"),
]


def table(columns):
    lines = ["| Metric | " + " | ".join(columns) + " |", "|---" * (len(columns) + 1) + "|"]
    return "\n".join(lines + [f"| {label} | " + " | ".join(show(m[key]) for m in columns.values()) + " |" for label, key in ROWS])


def main():
    raw = {p.stem: read_jsonl(p) for p in sorted((ROOT / "results/raw").glob("*.jsonl"))}
    dev = read_jsonl(ROOT / "data/dev.jsonl")
    # The tag marks the state that was measured, so rebuilding the report later changes nothing
    frozen = subprocess.run(["git", "log", "-1", "--format=%cs %h", "eval-freeze"], cwd=ROOT, capture_output=True, text=True, check=True)
    measured, commit = frozen.stdout.split()
    summary = {"date": measured, "model": MODEL, "commit": commit,
               "labelled_by": "Claude Opus (synthetic tickets, blind second labelling by a separate context, no human check)",
               "graded_by": "Claude Opus (separate context, no human check)"}
    summary["dev"] = {tag: score(dev, runs) for tag, runs in raw.items() if tag.startswith("dev-")}
    report = ["# Evaluation report", "", f"Measured on {summary['date']} at commit `{commit}` (tag `eval-freeze`), generated by `eval/score.py`. Model: `{MODEL}`. "
              "Tickets are synthetic; tickets, labels and draft grades come from Claude Opus, not from people.",
              "", "## Prompt versions on dev", "", table(summary["dev"])]

    if "test" in raw:
        test = read_jsonl(ROOT / "data/test.jsonl")
        runs = raw["test"]
        summary["prompt"] = runs[0]["prompt_version"]
        summary["test"] = score(test, runs)
        base = [{"ticket_id": t["id"], **classify(t["text"])} for t in test]
        summary["baseline"] = {k: v for k, v in score(test, base).items()
                               if k in ("category_accuracy", "category_macro_f1", "escalate_recall", "escalate_precision", "escalate_rate")}
        summary["transient_failures_retried"] = sum(len(r["failed_attempts"]) for r in runs)
        empty = {"value": None}
        report += ["", f"## Held-out test, prompt {summary['prompt']}", "",
                   table({"Workflow": summary["test"], "Keyword baseline": {key: empty for _, key in ROWS} | summary["baseline"]}),
                   "", f"Latency p50 {summary['test']['latency_s']['p50']} s, p95 {summary['test']['latency_s']['p95']} s. "
                   f"Average tokens per ticket: {summary['test']['tokens_per_ticket']['tokens_in']} in, {summary['test']['tokens_per_ticket']['tokens_out']} out. "
                   f"Transient Gemini failures retried: {summary['transient_failures_retried']}.",
                   "", "Drafts stopped by a check: " + ", ".join(f"`{k}` {v}" for k, v in summary["test"]["draft_checks_blocked"].items()) + "."]

        pairs = pair_up(test, runs)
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

        if "rep1" in raw and "rep2" in raw:
            first = {r["ticket_id"]: r for r in runs}
            trios = [(first[a["ticket_id"]], a, b) for a in raw["rep1"] for b in raw["rep2"] if a["ticket_id"] == b["ticket_id"]]
            summary["stability"] = {f"same_{f}": ratio(sum(len({r[f] for r in trio}) == 1 for trio in trios), len(trios))
                                    for f in ("route", "category")}
            report += ["", "## Stability over 3 runs", "", f"- Same route: {show(summary['stability']['same_route'])}",
                       f"- Same category: {show(summary['stability']['same_category'])}"]

    grades = read_jsonl(ROOT / "results/draft_grades.jsonl")
    if grades:
        count = Counter(g["grade"] for g in grades)
        summary["draft_grades"] = {g: ratio(count[g], len(grades)) for g in ("accept", "edit", "reject")}
        report += ["", "## Draft quality", "", f"{len(grades)} drafts graded by Claude Opus against `eval/RUBRIC.md`, without seeing labels or prompt version.", ""]
        report += [f"- {g}: {show(m)}" for g, m in summary["draft_grades"].items()]

    analysis = ROOT / "results/error_analysis.md"
    if analysis.exists():
        report += ["", analysis.read_text("utf-8").strip()]
    (ROOT / "results/summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "results/report.md").write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")
    print("wrote results/summary.json and results/report.md")


if __name__ == "__main__":
    main()
