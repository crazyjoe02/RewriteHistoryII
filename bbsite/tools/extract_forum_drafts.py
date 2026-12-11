"""Split the downloaded WIS draft-thread dump into raw_drafts/<year>_draft.txt files.
Keeps, for each round, the commissioner's results post with the most picks."""
import re, sys, collections
src = sys.argv[1]
posts = re.split(r"(?m)^(?==== POST \[)", open(src, encoding="utf-8").read())
by_year = collections.defaultdict(lambda: collections.defaultdict(list))
for p in posts:
    m = re.match(r"=== POST \[(.*?)\] p(\d+) by (.*)\n", p)
    if not m: continue
    title, body = m.group(1), p[m.end():]
    y = re.match(r"(\d{4})", title)
    if not y: continue
    year = int(y.group(1))
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    if not lines: continue
    r = next((re.match(r"^Round\s+(\d+)\b", l, re.I) for l in lines[:3]
              if re.match(r"^Round\s+(\d+)\b", l, re.I)), None)
    if not r: continue
    npicks = sum(1 for l in lines if re.search(r"[,.\-]\s*(P|C|1B|2B|3B|SS|LF|CF|RF|OF|DH|IF|UT)\s*$", l))
    by_year[year][int(r.group(1))].append((npicks, body))
for year, rounds in sorted(by_year.items()):
    out = []
    for rnd in sorted(rounds):
        best = max(rounds[rnd], key=lambda t: t[0])
        out.append(best[1].strip())
    open(f"raw_drafts/{year}_forum_draft.txt", "w", encoding="utf-8").write("\n\n".join(out) + "\n")
    print(year, "rounds", len(rounds), "picks", sum(max(t[0] for t in v) for v in rounds.values()))
