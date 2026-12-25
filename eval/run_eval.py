"""Send a ticket set through the real webhook, slowly enough for the free tier.

uv run eval/run_eval.py --split dev --prompt v1 --tag dev-v1 [--limit 5]
Run the same command again to continue after an interruption.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECONDS_PER_CALL = 60 / 12
TRANSIENT = {"429", "500", "502", "503", "504", "network"}


class Stopped(Exception):
    pass


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()] if path.exists() else []


def post(url, body):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=120) as r:
        return json.load(r), time.perf_counter() - started


def run_eval(tickets, prompt, tag, out_path, url, sleep=time.sleep):
    done = {r["ticket_id"] for r in read_jsonl(out_path)}
    todo = [t for t in tickets if t["id"] not in done]
    print(f"{tag}: {len(done)} done, {len(todo)} to go", flush=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for no, ticket in enumerate(todo, 1):
        failed = []
        while True:
            result, seconds = post(url, {"ticket_id": ticket["id"], "text": ticket["text"], "mode": "eval",
                                         "prompt_version": prompt, "run_tag": tag})
            if result["error_code"] not in TRANSIENT:
                break
            failed.append(result["error_code"])
            if len(failed) > 3:
                raise Stopped(f"{ticket['id']}: Gemini kept failing ({', '.join(failed)}). "
                              "Nothing was saved for this ticket; run the same command later to continue.")
            sleep(60)
        result.pop("review_url", None)
        with out_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({**result, "latency_s": round(seconds, 3), "failed_attempts": failed}, ensure_ascii=False) + "\n")
        if no % 10 == 0:
            print(f"{tag}: {no}/{len(todo)}", flush=True)
        sleep(max(0, result["llm_calls"] * SECONDS_PER_CALL - seconds))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=["dev", "test", "test2"], required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--limit", type=int, help="only the tickets whose id has the smallest sha256")
    args = parser.parse_args()
    tickets = read_jsonl(ROOT / "data" / ("dev.jsonl" if args.split == "dev" else f"{args.split}_text.jsonl"))
    if args.limit:
        tickets = sorted(tickets, key=lambda t: hashlib.sha256(t["id"].encode()).hexdigest())[:args.limit]
    url = f"http://localhost:{os.environ.get('N8N_PORT', '5678')}/webhook/ticket"
    try:
        run_eval(tickets, args.prompt, args.tag, ROOT / f"results/raw/{args.tag}.jsonl", url)
    except (Stopped, OSError) as e:
        sys.exit(f"Stopped. {e}")
    print(f"{args.tag}: finished", flush=True)


if __name__ == "__main__":
    main()
