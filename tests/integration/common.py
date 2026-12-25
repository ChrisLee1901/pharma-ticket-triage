import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
URL = f"http://localhost:{os.environ.get('N8N_PORT', '5678')}/webhook/ticket"


def send(ticket_id, text, mode="eval", run_tag="it", **extra):
    """Returns (HTTP status, JSON body)."""
    body = json.dumps({"ticket_id": ticket_id, "text": text, "mode": mode, "run_tag": run_tag, **extra}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=90) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        with e:
            raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw


def sql(query, database="app"):
    out = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "sh", "-c",
                          f"psql -U $POSTGRES_USER -d {database} -v ON_ERROR_STOP=1 -qAt"],
                         cwd=ROOT, input=query, capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def send_until_llm_answers(*args, tries=4, **kwargs):
    """The free tier returns 429 or 503 now and then; the workflow escalates those, a test wants an answer."""
    for left in reversed(range(tries)):
        status, out = send(*args, **kwargs)
        if status != 200 or out["error_code"] not in ("429", "500", "503", "network") or not left:
            return status, out
        time.sleep(5)
