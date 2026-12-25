"""Fail when a file that is tracked (or about to be) holds a secret, an email or a long number."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOOGLE_KEY = re.compile(r"AIza[0-9A-Za-z_-]{35}")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,})")
LONG_NUMBER = re.compile(r"(?<![0-9A-Za-z])\d{9,15}(?![0-9A-Za-z])")
CONTENT_DIRS = {"kb", "data", "docs"}


def env_values(path):
    if not path.exists():
        return []
    pairs = (line.split("=", 1) for line in path.read_text("utf-8").splitlines() if "=" in line)
    values = (value.strip().strip("'\"") for _, value in pairs)
    return [v for v in values if len(v) >= 8]


def scan(paths, root=ROOT):
    secrets = env_values(root / ".env")
    problems = []
    for path in paths:
        name = Path(path).relative_to(root).as_posix()
        text = Path(path).read_text("utf-8", errors="ignore")
        for no, line in enumerate(text.splitlines(), 1):
            if GOOGLE_KEY.search(line):
                problems.append(f"{name}:{no}: Google API key")
            if any(s in line for s in secrets):
                problems.append(f"{name}:{no}: value from .env")
            if any(domain != "example.com" for domain in EMAIL.findall(line)):
                problems.append(f"{name}:{no}: email address")
            if name.split("/")[0] in CONTENT_DIRS and LONG_NUMBER.search(line):
                problems.append(f"{name}:{no}: 9-15 digit number")
    return problems


def git_files():
    out = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"],
                         cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
    return [p for n in out.split("\0") if n and (p := ROOT / n).is_file()]


if __name__ == "__main__":
    found = scan(git_files())
    print("\n".join(found) or "clean")
    sys.exit(bool(found))
