#!/usr/bin/env python3
"""Checks that the READMEs agree with the SQL problems that exist.

  - the problem tables in sql-interview-problems/README.md list every NN-*.sql file once,
    in order, and the problem numbers run 01..N with no gaps;
  - every "<n> problems" claim and the Core/Advanced ranges in README.md match;
  - each file starts with its own problem number and has the scenario, prompt, schema and
    Spark SQL note the READMEs promise;
  - relative links resolve and no tracked file has an em or en dash.
Usage (repo root): python .github/checks/consistency.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
DIR = "sql-interview-problems"
ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
        "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
        "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty"]
WORDS = {(ONES[n] if n < 20 else TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")): n
         for n in range(60)}
NUMBER = r"(\d+|" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")"
fails: list[str] = []


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8").replace("\r\n", "\n")


def tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [f for f in out.stdout.splitlines() if (ROOT / f).is_file()]


files = tracked()
problems = sorted(f.removeprefix(DIR + "/") for f in files
                  if re.fullmatch(rf"{DIR}/\d\d-[\w-]+\.sql", f))
N = len(problems)
numbers = [int(p[:2]) for p in problems]
if numbers != list(range(1, N + 1)):
    fails.append(f"problem numbers should run 01..{N:02d} with no gaps or repeats: {numbers}")

index = read(f"{DIR}/README.md")
rows = re.findall(r"^\| (\d\d) \| \[[^\]]+\]\(([\w-]+\.sql)\)", index, re.MULTILINE)
if [file for _, file in rows] != problems:
    fails.append(f"{DIR}/README.md tables don't list every problem once, in order")
fails += [f"{DIR}/README.md: row {num} links {file}" for num, file in rows if not file.startswith(num)]

readme = read("README.md")
for label, text in [("README.md", readme), (f"{DIR}/README.md", index)]:
    for m in re.finditer(rf"\b{NUMBER}\s+(?:[\w-]+\s+){{0,2}}?problems?\b", text, re.IGNORECASE):
        n = int(m[1]) if m[1].isdigit() else WORDS[m[1].lower()]
        if n != N:
            fails.append(f'{label}: says "{m[0]}" but there are {N} problems')
tiers = [(int(a), int(b)) for a, b in re.findall(r"\*\*\w+ \((\d+)-(\d+)\):\*\*", readme)]
if [n for a, b in tiers for n in range(a, b + 1)] != list(range(1, N + 1)):
    fails.append(f"README.md: the tier ranges {tiers} should cover 1-{N} exactly once")

for p in problems:
    sql = read(f"{DIR}/{p}")
    if not sql.startswith(f"-- Problem {p[:2]}: "):
        fails.append(f"{p}: should start with '-- Problem {p[:2]}: '")
    missing = [s for s in ("Scenario", "Prompt", "Schema") if f"\n-- {s}" not in sql]
    if "Spark" not in sql:
        missing.append("a Spark dialect note")
    if missing:
        fails.append(f"{p}: missing {', '.join(missing)}")

for f in files:
    if f.endswith(".md"):
        for target in re.findall(r"\]\(([^)\s]+)\)", read(f)):
            target = target.split("#")[0]
            if target and not re.match(r"[a-z]+:", target) and not ((ROOT / f).parent / target).exists():
                fails.append(f"{f}: broken relative link: {target}")
    for i, line in enumerate(read(f).splitlines(), 1):
        if re.search("[\u2013\u2014]", line):
            fails.append(f"{f}:{i}: em/en dash: {line.strip()[:80]}")

if fails:
    print(f"{len(fails)} consistency problem(s):\n" + "\n".join(fails), file=sys.stderr)
    sys.exit(1)
print(f"Consistency: {N} problems; READMEs, tables, tiers, file headers, links and dashes agree.")
