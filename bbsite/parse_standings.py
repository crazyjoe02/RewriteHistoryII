"""Turn standings copied from WhatIfSports into data/<season>/standings.csv files.

Usage:  python parse_standings.py standings.txt

standings.txt holds one or more seasons pasted straight from the WIS standings
page, each starting with a line that is just the year, e.g.:

    1919
    National League Standings
    East    W-L    PCT  GB  MagN  Home  Away  Owner
    Boston Braves   97-65   0.599   -   x   44-37   53-28   brian1648
    ...
    American League Standings
    ...

Each pasted team name is matched to its franchise in data/franchises.csv, and
the standings get that franchise's actual MLB name for the season (e.g. Boston
Bees 1936-40), whatever WIS calls the team. Season tags WIS adds ("Cincinnati
Reds '19", "1919 St. Louis Cardinals") are ignored.
"""
import csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FIELDS = ["Season", "League", "Division", "TeamAbbr", "TeamName", "W", "L", "PCT", "GB",
          "DivRecord", "OneRunRecord", "ExtraInnRecord", "RF", "RA", "ExpPct", "Home", "Away", "Owner"]


ALIASES = {"philadelphia a's": "philadelphia athletics",
           "chicago black sox": "chicago white sox",
           "white sox": "chicago white sox",
           "forbes pirates": "pittsburgh pirates",
           "ny giants": "new york giants",
           "saint louis browns": "st. louis browns",
           "washington ogre": "washington senators",
           "san fran giants": "san francisco giants",
           "los angelas dodgers": "los angeles dodgers",
           "minni twin ogre": "minnesota twins",
           "mini twin ogre": "minnesota twins",
           "mini mini twin ogre": "minnesota twins",
           "mini twin ogier": "minnesota twins",
           "phiadelphia phillies": "philadelphia phillies",
           "ny mets": "new york mets",
           "n.y. mets": "new york mets",
           "n,y. mets": "new york mets",
           "cal angeles": "california angels",
           "houston colt 45's": "houston colt .45s",
           "houston colt 45s": "houston colt .45s",
           "senators of washington": "washington senators",
           "athletics of philadelphia": "philadelphia athletics"}


def clean_name(name):
    name = re.sub(r"\s*\(\d{2}\)$", "", name.strip())     # "Chicago White Sox(26)"
    name = re.sub(r"\s+'?\d{2}$", "", name)                  # "Cincinnati Reds '19", "Detroit Tigers 24"
    name = re.sub(r"^(18|19|20)\d{2}\s+", "", name)          # "1919 St. Louis Cardinals"
    name = re.sub(r"^\d{2}\s+", "", name)                    # "71 Cleveland Indians"
    name = re.sub(r"\s+(18|19|20)\d{2}$", "", name)          # "Cleveland Indians 1919"
    name = re.sub(r"\s+", " ", name).strip().lower()
    return ALIASES.get(name, name)


def eras_for(season, eras):
    return [e for e in eras if int(e["StartSeason"]) <= season
            and (not e["EndSeason"] or int(e["EndSeason"]) >= season)]


def main(path):
    eras = list(csv.DictReader(open(os.path.join(DATA, "franchises.csv"), encoding="utf-8")))
    # WIS league IDs (the cLID in "View ... Standings" links) tell us the season
    # when a paste has no year in it.
    ids_path = os.path.join(DATA, "wis_league_ids.csv")
    season_by_clid = {}
    if os.path.exists(ids_path):
        season_by_clid = {r["cLID"]: int(r["Season"]) for r in csv.DictReader(open(ids_path, encoding="utf-8"))}
    seasons, season, league, division, problems = {}, None, None, "", []
    guessed = False
    for raw in open(path, encoding="utf-8"):
        line = raw.strip()
        clid = re.search(r"cLID=(\d+)", line)
        if clid and clid.group(1) in season_by_clid:   # link line: season from the league ID
            found = season_by_clid[clid.group(1)]
            if guessed:
                problems[:] = [p for p in problems if not p.endswith(f"assumed {season}")]
                if season != found and season in seasons and not seasons[season]:
                    del seasons[season]
            season, guessed = found, False
            seasons.setdefault(season, [])
        year_link = re.match(r"((?:18|19|20)\d{2})\s+\[View", line)
        if year_link:                                  # "1930 [View Advanced Standings](...)"
            season, league = int(year_link.group(1)), "NL"
            seasons.setdefault(season, [])
            continue
        div = re.match(r"(East|West|Central)\b", line)
        if div:                                        # division header row
            division = div.group(1)
            continue
        if not line or line.startswith("[") or "W-L" in line:
            continue
        if re.fullmatch(r"(18|19|20)\d{2}", line):
            season = int(line)
            seasons.setdefault(season, [])
            continue
        if "Standings" in line:
            league = "NL" if "National" in line else "AL"
            division = ""
            year = re.match(r"((?:18|19|20)\d{2})\s", line)
            if year:                                   # "1920 National League Standings"
                season = int(year.group(1))
            elif league == "NL" and season is not None and seasons.get(season):
                season += 1                            # NL header with no year: next season
                guessed = True
                problems.append(f"no year given before a season; assumed {season}")
            if season is not None:
                seasons.setdefault(season, [])
            continue
        parts = [p for p in re.split(r"\t+|\s{2,}", line) if p.strip()]
        if len(parts) < 7 or season is None:
            problems.append(f"skipped line: {line}")
            continue
        name, wl, pct, gb = parts[0], parts[1], parts[2], parts[3]
        home, away, owner = parts[-3], parts[-2], parts[-1]
        # Find the franchise from the pasted name, then use that franchise's real
        # MLB name for this season from franchises.csv (the pasted name is ignored).
        active = eras_for(season, eras)
        wanted = clean_name(name)
        match = [e for e in active if e["FranchiseName"].lower() == wanted]
        if not match:
            fids = {e["FranchiseID"] for e in eras if e["FranchiseName"].lower() == wanted}
            match = [e for e in active if e["FranchiseID"] in fids]
        if len(match) != 1:
            problems.append(f"{season}: no single franchise matches '{name}'")
            continue
        w, l = wl.split("-")
        row = {"Season": season, "League": league, "Division": division, "TeamAbbr": match[0]["Abbr"],
               "TeamName": match[0]["FranchiseName"], "W": w, "L": l, "PCT": pct, "GB": gb,
               "Owner": owner}
        advanced = (len(parts) >= 11 and re.fullmatch(r"\d+", parts[-4] or "")
                    and re.fullmatch(r"\d+", parts[-3] or "") and re.fullmatch(r"\d?\.\d+", parts[-2] or ""))
        if advanced:   # Advanced Standings: Division, 1-Run G, Extra Inn, RS, RA, Exp.%
            row.update({"DivRecord": parts[-7], "OneRunRecord": parts[-6], "ExtraInnRecord": parts[-5],
                        "RF": parts[-4], "RA": parts[-3], "ExpPct": parts[-2]})
        else:          # Basic Standings: Home, Away
            row.update({"Home": home, "Away": away})
        seasons[season].append(row)

    for season, rows in sorted(seasons.items()):
        # A league with a single division (every WIS page says "East") has no divisions.
        for lg in ("AL", "NL"):
            divs = {r["Division"] for r in rows if r["League"] == lg}
            if len(divs) < 2:
                for r in rows:
                    if r["League"] == lg:
                        r["Division"] = ""
        expected = len(eras_for(season, eras))
        if len(rows) != expected:
            problems.append(f"{season}: found {len(rows)} teams, franchises.csv expects {expected}")
        for r in rows:  # division records only mean something once leagues have divisions
            if not r["Division"]:
                r.pop("DivRecord", None)
        # Merge with what is already saved, so basic standings (Home/Away) and
        # advanced standings (1-run, extra innings, RS/RA, Exp.%) can be pasted separately.
        out_path = os.path.join(DATA, str(season), "standings.csv")
        existing = {}
        if os.path.exists(out_path):
            existing = {r["TeamAbbr"]: r for r in csv.DictReader(open(out_path, encoding="utf-8"))}
        merged = []
        for r in rows:
            base = dict(existing.get(r["TeamAbbr"], {}))
            base.update({k: v for k, v in r.items() if v is not None})
            merged.append(base)
        os.makedirs(os.path.join(DATA, str(season)), exist_ok=True)
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            wr.writeheader()
            wr.writerows({k: m.get(k, "") for k in FIELDS} for m in merged)
        print(f"wrote data/{season}/standings.csv ({len(rows)} teams)")
    for p in problems:
        print("CHECK:", p)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "standings.txt")
