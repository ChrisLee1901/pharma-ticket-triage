# /// script
# requires-python = ">=3.12"
# dependencies = ["bcrypt"]
# ///
"""Bring the whole demo up from a GEMINI_API_KEY. Safe to run again."""
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_workflow
import seed

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_ID = "triagemain000001"
GEMINI_HOST = "https://generativelanguage.googleapis.com"


def bcrypt_hash(password):
    import bcrypt
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(10)).decode()


def ensure_env(path, hash_password=bcrypt_hash):
    """Fill in missing secrets, never touch existing values."""
    text = path.read_text("utf-8-sig") if path.exists() else ""
    env = {}
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            name, value = line.split("=", 1)
            env[name.strip()] = value.strip().strip("'\"")
    if not env.get("GEMINI_API_KEY"):
        sys.exit(f"Missing Gemini key. Add this line to {path}:\nGEMINI_API_KEY=<your free key from https://aistudio.google.com/apikey>")

    new = {}
    for name, make in {
        "POSTGRES_USER": lambda: "triage",
        "POSTGRES_PASSWORD": lambda: secrets.token_hex(16),
        "N8N_ENCRYPTION_KEY": lambda: secrets.token_hex(24),
        "N8N_OWNER_PASSWORD": lambda: "Aa1" + secrets.token_hex(12),
    }.items():
        if not env.get(name):
            env[name] = new[name] = make()
    if "N8N_OWNER_PASSWORD" in new or not env.get("N8N_OWNER_PASSWORD_HASH"):
        env["N8N_OWNER_PASSWORD_HASH"] = hash_password(env["N8N_OWNER_PASSWORD"])
        # Single quotes stop Compose from expanding the $ in the hash
        new["N8N_OWNER_PASSWORD_HASH"] = f"'{env['N8N_OWNER_PASSWORD_HASH']}'"
    if new:
        if text and not text.endswith("\n"):
            text += "\n"
        path.write_text(text + "".join(f"{k}={v}\n" for k, v in new.items()), encoding="utf-8", newline="\n")
    return env


def compose(*args, stdin=None):
    r = subprocess.run(["docker", "compose", *args], cwd=ROOT, input=stdin, text=True,
                       encoding="utf-8", capture_output=True)
    if r.returncode:
        sys.exit(f"docker compose {' '.join(args[:4])} failed:\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
    return r.stdout + r.stderr


def psql(env, sql, *args):
    return compose("exec", "-T", "postgres", "psql", "-U", env["POSTGRES_USER"], "-d", "app",
                   "-v", "ON_ERROR_STOP=1", "-q", *args, stdin=sql)


def import_credentials(env, gemini_host=GEMINI_HOST):
    creds = [
        {"id": "pgtriage", "name": "App Postgres", "type": "postgres", "data": {
            "host": "postgres", "port": 5432, "database": "app", "user": env["POSTGRES_USER"],
            "password": env["POSTGRES_PASSWORD"], "ssl": "disable"}},
        {"id": "gemini", "name": "Gemini", "type": "googlePalmApi", "data": {
            "host": gemini_host, "apiKey": env["GEMINI_API_KEY"]}},
    ]
    script = ("umask 077; trap 'rm -f /tmp/creds.decrypted.json' EXIT; cat > /tmp/creds.decrypted.json; "
              "n8n import:credentials --input=/tmp/creds.decrypted.json")
    log = compose("exec", "-T", "n8n", "sh", "-c", script, stdin=json.dumps(creds))
    # The command can exit 0 after a failed import
    if "Successfully imported 2 credentials" not in log:
        sys.exit("Credential import failed:\n" + log[-2000:])


def wait_for_webhook(url, workflow, seconds=60):
    """An empty body gets a 400 naming the build that answered; wait for the one just imported."""
    deadline = time.time() + seconds
    last = None
    while time.time() < deadline:
        request = urllib.request.Request(url, b"{}", {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=10) as r:
                last = f"HTTP {r.status}"
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code} {e.read().decode('utf-8', 'replace')[:200]}"
            build = re.search(r'"build":"(\w+)"', last)
            if e.code == 400 and build and build[1] in workflow:
                return
        except OSError as e:
            last = e
        time.sleep(1)
    sys.exit(f"Webhook {url} is not ready after {seconds}s (last answer: {last}). See: docker compose logs n8n")


def main():
    try:
        subprocess.run(["docker", "info"], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        sys.exit("Docker is not running. Start Docker Desktop and run this again.")
    env = ensure_env(ROOT / ".env")
    print("starting containers (the first run downloads images)")
    compose("up", "-d", "--wait")
    for name in ("schema.sql", "queue.sql"):
        psql(env, (ROOT / "db" / name).read_text("utf-8"))
    seed.seed(lambda sql: psql(env, sql))
    workflow = build_workflow.main()
    # Each n8n CLI call takes ~10 s to start, so the two imports run side by side
    with ThreadPoolExecutor() as pool:
        for job in (pool.submit(import_credentials, env),
                    pool.submit(compose, "exec", "-T", "n8n", "n8n", "import:workflow", "--input=/files/triage.json")):
            job.result()
    compose("exec", "-T", "n8n", "n8n", "publish:workflow", f"--id={WORKFLOW_ID}")
    base = f"http://localhost:{os.environ.get('N8N_PORT') or env.get('N8N_PORT') or 5678}"
    wait_for_webhook(f"{base}/webhook/ticket", workflow)
    print(f"ready: POST {base}/webhook/ticket, n8n editor {base} (owner@example.com, password in .env)")


if __name__ == "__main__":
    main()
