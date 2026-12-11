"""Convert coled-style draft posts (1925-1932: '1. Team (owner) via X and Y 1pm Name-POS')
from the forum dump into the tab format parse_draft.py reads."""
import csv, re, sys
ORD = {"first":1,"second":2,"third":3,"fourth":4,"fifth":5,"sixth":6,"seventh":7,"eighth":8,"ninth":9,"tenth":10}
POS = r"(P|C|1B|2B|3B|SS|LF|CF|RF|OF|DH|IF|UT)"
eras = list(csv.DictReader(open("data/franchises.csv", encoding="utf-8")))
teams = {e["FranchiseName"] for e in eras} | {"Philadelphia A's", "Chicago Black Sox", "Boston Rec Sox",
         "Boson Red Sox", "Philadelphia As", "Brooklyn Robins", "New York Giants"}
teams = sorted(teams, key=len, reverse=True)
src, year = sys.argv[1], sys.argv[2]
posts = re.split(r"(?m)^(?==== POST \[)", open(src, encoding="utf-8").read())
out = []
for p in posts:
    m = re.match(r"=== POST \[(.*?)\] p\d+ by .*\n", p)
    if not m or not m.group(1).startswith(year): continue
    lines = [l.strip() for l in p[m.end():].splitlines() if l.strip()]
    rnd = None
    for l in lines[:3]:
        r = re.match(r"^Round\s+(\d+)", l, re.I) or re.match(r"^(\w+)\s+round", l, re.I)
        if r:
            g = r.group(1).lower()
            rnd = int(g) if g.isdigit() else ORD.get(g)
            if rnd: break
    if not rnd: continue
    block = [f"Round {rnd}", "Team\tPick"]
    for l in lines:
        l = re.sub(r"^\d+(\.\d+)?\.?\s*", "", l).replace("Detoit Tigers", "Detroit Tigers")
        l = re.sub(r"\((\w+) (?=[A-Z])", r"(\1) ", l)                      # "(dn3524 Heinie" -> "(dn3524) Heinie"
        t = next((t for t in teams if l.lower().startswith(t.lower())), None)
        if not t: continue
        rest = l[len(t):].strip()
        rest = re.sub(r"^\.?\s*\([^)]*\)?\.?", "", rest).strip()           # (owner)
        via = re.match(r"^via\s+([A-Z][A-Za-z']{1,3}(?:\s*(?:,|and|&)\s*[A-Z][A-Za-z']{1,3})*)\s*", rest)
        vias = ""
        if via:
            vias = ", ".join(v.strip() for v in re.split(r",|and|&", via.group(1)) if v.strip())
            vias = vias.replace("A's", "PHA").replace("CBS", "CHW")
            rest = rest[via.end():]
        rest = re.sub(r"^(\d{1,2}(:\d\d)?\s*[ap]\.?m\.?|noon)\s*", "", rest, flags=re.I).strip()
        pm = re.match(rf"^(.+?)\s*-\s*{POS}\s*$", rest)
        if not pm: continue
        team = t.replace("Boston Rec Sox", "Boston Red Sox").replace("Boson Red Sox", "Boston Red Sox")
        block.append(f"{team}{' via ' + vias if vias else ''}\t{pm.group(1).strip()}, {pm.group(2)}")
    if len(block) > 2:
        out.append("\n".join(block))
open(f"raw_drafts/{year}_forum_draft.txt", "w", encoding="utf-8").write("\n\n".join(out) + "\n")
print(year, "posts", len(out))
