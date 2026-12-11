#!/usr/bin/env python3
"""Build data/bio.csv (Baseball-Reference biographical data) for every real player in the league.

Source: the Lahman / Chadwick "People.csv" register, which carries Baseball-Reference's own
player IDs (bbrefID) and the same birth/death/size data shown on Baseball-Reference.
    python3 build_bio.py /tmp/People.csv

Matching: first + last name (ignoring Jr./Sr. and the hidden "#2" same-name marker), then the
real career that best overlaps the seasons he played in this league.  "George J. Burns" style
middle initials are checked against the given name.  OVERRIDES pins names the register spells
differently.  WhatIfSports-generated prospects are skipped.
Death dates are stored in full; the site only shows them when the death came before 1972.
"""
import csv, glob, os, re, sys, collections, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/People.csv"

OVERRIDES = {
    # sim spelling / nickname -> register playerID
    "Allan Russell": "russeal01", "Catfish Metkovich": "metkoca01", "Dickie Kerr": "kerrdi01",
    "Duke Gillespie": "gilledu01", "Ellie Hendricks": "hendrel01", "Emmett McCann": "mccanem01",
    "Frank Baker": "bakerfr01", "Freddy Lindstrom": "lindsfr01", "Harvey McClellan": "mccleha01",
    "Hy Myers": "myershy01", "Jim Joe Edwards": "edwarji01", "Joe Bush": "bushjo01", "Joe Jackson": "jacksjo01",
    "Johnny Briggs": "briggjo02", "Johnny Romano": "romanjo01", "Johnny Roseboro": "rosebjo01",
    "Johnny Tobin": "tobinjo02", "Junior Thompson": "thompju01", "Len Randle": "randlle01",
    "Mike Dela Hoz": "delahmi01", "Monte Kennedy": "kennemo01", "Otie Clark": "clarkot01",
    "Pete Laydon": "laydope01", "Pinky Pittinger": "pittipi01", "Randy Reese": "reesera01",
    "Roy Weir": "weirro01", "Sammy Byrd": "byrdsa01", "Si Rosenthal": "rosensi01",
    "Steve Souchock": "souchst01", "Sweetbreads Bailey": "bailesw01", "Tilly Walker": "walketi01",
    "Vic Frasier": "frasivi01",
    # same-name players told apart in data/player_splits.csv
    "Earl Smith": "smithea01", "Earl Smith #2": "smithea02",
    "Bob Miller": "millebo02", "Bob Miller #2": "millebo04",
}
NICK = {  # sim first name -> register first names to try as well
    "Dom": ["Dominic"], "Ed": ["Eddie"], "Eddie": ["Ed"], "Al": ["Alvin"],
}
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", s.lower())


def date(y, m, d):
    if not y:
        return ""
    if m and d:
        return f"{MONTHS[int(m)]} {int(d)}, {y}"
    return str(y)


def place(city, state, country):
    parts = [x for x in (city, state) if x]
    if country and country != "USA":
        parts.append(country)
    return ", ".join(parts)


def main():
    people = list(csv.DictReader(open(SRC, encoding="utf-8")))
    by_id = {p["playerID"]: p for p in people}
    by_name = collections.defaultdict(list)
    by_last = collections.defaultdict(list)
    for p in people:
        if not p["debut"]:
            continue
        by_name[(norm(p["nameFirst"]), norm(p["nameLast"]))].append(p)
        by_last[norm(p["nameLast"])].append(p)

    league = {}          # display name -> {"prospect": bool, "seasons": set}
    for f in sorted(glob.glob(os.path.join(HERE, "data", "*", "batting.csv")) +
                    glob.glob(os.path.join(HERE, "data", "*", "pitching.csv"))):
        season = int(os.path.basename(os.path.dirname(f)))
        for r in csv.DictReader(open(f, encoding="utf-8")):
            last, first = [x.strip() for x in r["Player"].split(",", 1)]
            mark = re.search(r"\s*(#\d+)$", first)
            nm = f"{first[:mark.start()].strip()} {last} {mark.group(1)}" if mark else f"{first} {last}"
            d = league.setdefault(nm, {"prospect": True, "seasons": set(), "first": first, "last": last})
            d["seasons"].add(season)
            if r.get("Prospect") != "Y":
                d["prospect"] = False      # skipped only if every row is a WIS-generated prospect

    used = collections.Counter()
    out, unmatched = [], []
    for nm, info in sorted(league.items()):
        if info["prospect"]:
            continue
        first = re.sub(r"\s*#\d+$", "", info["first"]).strip()
        last = info["last"]
        suffix = ""
        m = re.search(r"\s+(Jr\.|Sr\.|II|III)$", first) or re.search(r"\s+(Jr\.|Sr\.|II|III)$", last)
        if m:
            suffix = m.group(1)
            first = re.sub(r"\s+(Jr\.|Sr\.|II|III)$", "", first)
            last = re.sub(r"\s+(Jr\.|Sr\.|II|III)$", "", last)
        initial = None
        mi = re.match(r"^(\S+)\s+([A-Z])\.$", first)          # "George J." -> George + J
        if mi:
            first, initial = mi.group(1), mi.group(2)
        lo, hi = min(info["seasons"]), max(info["seasons"])

        if nm in OVERRIDES:
            p = by_id.get(OVERRIDES[nm])
        else:
            cands = list(by_name[(norm(first), norm(last))])
            for alt in NICK.get(first, []):
                cands += by_name[(norm(alt), norm(last))]
            if not cands:   # nickname in the sim, given name in the register ("Alvin Crowder" = General Crowder)
                cands = [c for c in by_last[norm(last)]
                         if norm(first) in [norm(w) for w in c["nameGiven"].split()]]
            cands = list({c["playerID"]: c for c in cands}.values())
            if initial:
                cands = [c for c in cands if any(w.startswith(initial) for w in c["nameGiven"].split()[1:])] or cands

            def score(c):
                d, f = int(c["debut"][:4]), int((c["finalGame"] or c["debut"])[:4])
                overlap = max(0, min(f, hi) - max(d, lo) + 1)
                return (overlap, -abs(d - lo))
            cands = [c for c in cands if int(c["debut"][:4]) <= hi + 2 and int((c["finalGame"] or c["debut"])[:4]) >= lo - 2]
            if suffix == "Jr.":
                cands = [c for c in cands if c["playerID"][-2:] != "01"] or cands
            p = max(cands, key=score) if cands else None
            if p is not None and len(cands) > 1:
                best = score(p)
                if sum(1 for c in cands if score(c) == best) > 1:
                    p = None            # genuinely ambiguous: leave out rather than guess
        if p is None:
            unmatched.append(nm)
            continue
        used[p["playerID"]] += 1
        h = int(p["height"]) if p["height"] else None
        out.append({
            "Player": nm, "bbrefID": p["bbrefID"] or p["playerID"],
            "FullName": f"{p['nameGiven']} {p['nameLast']}".strip(),
            "Born": date(p["birthYear"], p["birthMonth"], p["birthDay"]),
            "BirthYear": p["birthYear"], "BirthMonth": p["birthMonth"], "BirthDay": p["birthDay"],
            "BirthPlace": place(p["birthCity"], p["birthState"], p["birthCountry"]),
            "Died": date(p["deathYear"], p["deathMonth"], p["deathDay"]),
            "DeathPlace": place(p["deathCity"], p["deathState"], p["deathCountry"]),
            "Height": f"{h // 12}-{h % 12}" if h else "", "Weight": p["weight"],
            "Bats": {"R": "Right", "L": "Left", "B": "Both"}.get(p["bats"], ""),
            "Throws": {"R": "Right", "L": "Left"}.get(p["throws"], ""),
            "MLBDebut": p["debut"], "MLBFinal": p["finalGame"],
        })
    dup = [k for k, v in used.items() if v > 1]
    with open(os.path.join(HERE, "data", "bio.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    print(f"bio rows: {len(out)}   unmatched real players: {len(unmatched)}   register IDs used twice: {dup}")
    with open("/tmp/bio_unmatched.txt", "w") as fo:
        fo.write("\n".join(unmatched))


if __name__ == "__main__":
    main()
