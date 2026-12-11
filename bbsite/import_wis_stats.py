"""Split a WhatIfSports stats download into data/<season>/{batting,pitching,fielding}.csv.

Usage:  python import_wis_stats.py RewriteHistoryII_stats_1919-1971.csv
        python compute_war.py
        python build.py

The input is the combined file collected from the WIS "Player Statistics" pages:
sections headed "### batting", "### pitching", "### fielding",
"### postseason_batting" and "### postseason_pitching". WIS returns a stats
table on the playoff page for every team, so postseason rows are kept only for
the teams that actually played in the postseason (data/postseason_results.csv).
Each row starts with the WIS league ID and the WIS team name, e.g.
"110931,Cincinnati Reds '19 (crazyjoe02),...".

Site conventions applied:
  * The league ID gives the season (data/wis_league_ids.csv).
  * The WIS team name is matched to its franchise for that season
    (same matching as parse_standings.py), so "Forbes Pirates" -> PIT, etc.
  * "(P)" / "(AAA/P)" players are prospects: kept, flagged Prospect=Y.
  * "(AAA)" tags are stripped from names.
  * WIS roster-filler players (modern card years such as 2026 with no prospect
    tag) are skipped: they get no season stats or player pages.
  * Innings are written baseball-style (WIS "x.3" / "x.7" -> "x.1" / "x.2").
  * Two different players WIS lists under one name are told apart with
    data/player_splits.csv (Season,Team,Player,NewName), e.g. the two
    George Burnses -> "Burns, George J." (CIN/NYY/BOS) and "Burns, George H." (DET).
  * Only seasons present in the file are rewritten; other files are untouched.
"""
import csv, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
sys.path.insert(0, HERE)
from parse_standings import clean_name, eras_for  # noqa: E402

BAT_COLS = ["Player", "Team", "Lg", "SN", "B", "G", "AB", "R", "H", "2B", "3B", "HR", "RBI", "BB", "SO",
            "HBP", "SB", "CS", "AVG", "OBP", "SLG", "OPS", "STRK", "L STRK", "Prospect"]
PIT_COLS = ["Player", "Team", "League", "SN", "T", "G", "GS", "CG", "SHO", "W", "L", "SV", "SVO", "IP", "H",
            "R", "ER", "HR", "BB", "SO", "OAV", "OBP", "SLG", "WHIP", "ERA", "Prospect"]
FLD_COLS = ["Player", "Team", "Lg", "SN", "Pos", "GP", "GS", "Inn", "E", "PO", "A", "DP", "GoodPlays",
            "PoorPlays", "FPct", "RF", "SB", "CS", "CERA", "PB", "PK", "Prospect"]  # WIS gives no SB/CS/CERA/PB/PK
PS_BAT_COLS = ["Player", "Team", "SN", "B", "G", "AB", "R", "H", "2B", "3B", "HR", "RBI", "BB", "SO", "HBP",
               "SB", "CS", "AVG", "OBP", "SLG", "OPS", "PA", "SF", "SH", "Prospect"]
PS_PIT_COLS = ["Player", "Team", "SN", "T", "G", "GS", "CG", "SHO", "W", "L", "SV", "SVO", "IP", "H", "R", "ER",
               "HR", "BB", "SO", "OAV", "OBP", "SLG", "WHIP", "ERA", "BFP", "HBP", "WP", "BK", "Prospect"]
FLD_RENAME = {"G": "GP", "+": "GoodPlays", "-": "PoorPlays", "Fld%": "FPct"}


def innings(v):
    """WIS writes thirds as .3/.7; the site (like Baseball-Reference) uses .1/.2."""
    v = str(v).replace(",", "").strip()
    whole, _, frac = v.partition(".")
    frac = {"3": "1", "7": "2"}.get(frac[:1], frac[:1] or "0")
    return f"{whole or 0}.{frac}"


def main(path):
    season_by_lid = {r["cLID"]: int(r["Season"]) for r in csv.DictReader(open(os.path.join(DATA, "wis_league_ids.csv")))}
    eras = list(csv.DictReader(open(os.path.join(DATA, "franchises.csv"), encoding="utf-8")))

    team_cache, problems = {}, set()
    splits = {}
    sp_path = os.path.join(DATA, "player_splits.csv")
    if os.path.exists(sp_path):
        for r in csv.DictReader(open(sp_path, encoding="utf-8")):
            splits[(int(r["Season"]), r["Team"], r["Player"])] = r["NewName"]
    playoff_teams = defaultdict(set)
    pr_path = os.path.join(DATA, "postseason_results.csv")
    if os.path.exists(pr_path):
        for r in csv.DictReader(open(pr_path, encoding="utf-8")):
            playoff_teams[int(r["Season"])].update([r["WinnerAbbr"], r["LoserAbbr"]])

    def team_for(season, wis_team):
        key = (season, wis_team)
        if key in team_cache:
            return team_cache[key]
        name = re.sub(r"\s*\([^)]*\)\s*$", "", wis_team)          # drop "(owner)"
        wanted = clean_name(name)
        active = eras_for(season, eras)
        match = [e for e in active if e["FranchiseName"].lower() == wanted]
        if not match:
            fids = {e["FranchiseID"] for e in eras if e["FranchiseName"].lower() == wanted}
            match = [e for e in active if e["FranchiseID"] in fids]
        team_cache[key] = match[0] if len(match) == 1 else None
        if len(match) != 1:
            problems.add(f"{season}: no franchise matches WIS team '{wis_team}'")
        return team_cache[key]

    out = {"batting": defaultdict(list), "pitching": defaultdict(list), "fielding": defaultdict(list),
           "postseason_batting": defaultdict(list), "postseason_pitching": defaultdict(list)}
    skipped = defaultdict(int)
    section, head = None, None
    for row in csv.reader(open(path, encoding="utf-8-sig")):
        if not row:
            continue
        if row[0].startswith("### "):
            section, head = row[0][4:].strip(), None
            continue
        if section not in out:
            continue
        if head is None:
            head = row
            continue
        rec = dict(zip(head, row))
        season = season_by_lid.get(rec["LeagueID"])
        if season is None:
            problems.add(f"unknown WIS league ID {rec['LeagueID']}")
            continue
        team = team_for(season, rec["WISTeam"])
        if not team:
            continue
        tag = re.search(r"\s*\(([^)]*)\)\s*$", rec["Player"])
        tag = tag.group(1).upper() if tag else ""
        rec["Player"] = re.sub(r"\s*\([^)]*\)\s*$", "", rec["Player"]).strip()
        prospect = "P" in tag.split("/")
        if not prospect and rec.get("SN", "").isdigit() and int(rec["SN"]) >= 1990:
            skipped[section] += 1          # WIS roster filler
            continue
        rec["Prospect"] = "Y" if prospect else ""
        rec["SN"] = str(season)   # WIS gives a prospect's card year (e.g. 2026); show the season he played
        rec["Team"] = team["Abbr"]
        rec["Player"] = splits.get((season, team["Abbr"], rec["Player"]), rec["Player"])
        if section.startswith("postseason"):
            if team["Abbr"] not in playoff_teams.get(season, ()):
                continue                      # not a playoff team: WIS shows other numbers here
            if section == "postseason_pitching":
                rec["G"] = rec.pop("GP", "")
                rec["IP"] = innings(rec.get("IP", "0"))
            out[section][season].append({c: rec.get(c, "") for c in
                                         (PS_PIT_COLS if section == "postseason_pitching" else PS_BAT_COLS)})
            continue
        if section == "pitching":
            rec["League"] = team["League"]
            rec["IP"] = innings(rec.get("IP", "0"))
            cols = PIT_COLS
        else:
            rec["Lg"] = team["League"]
            cols = BAT_COLS
            if section == "fielding":
                for a, b in FLD_RENAME.items():
                    rec[b] = rec.pop(a, "")
                rec["Inn"] = innings(rec.get("Inn", "0"))
                cols = FLD_COLS
        out[section][season].append({c: rec.get(c, "") for c in cols})

    cols_for = {"batting": BAT_COLS, "pitching": PIT_COLS, "fielding": FLD_COLS,
                "postseason_batting": PS_BAT_COLS, "postseason_pitching": PS_PIT_COLS}
    for section, by_season in out.items():
        for season, rows in sorted(by_season.items()):
            os.makedirs(os.path.join(DATA, str(season)), exist_ok=True)
            with open(os.path.join(DATA, str(season), f"{section}.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols_for[section])
                w.writeheader()
                w.writerows(rows)
        print(f"{section}: {sum(len(r) for r in by_season.values())} rows in {len(by_season)} seasons"
              f" ({skipped[section]} roster-filler rows skipped)")
    for p in sorted(problems):
        print("CHECK:", p)


if __name__ == "__main__":
    main(sys.argv[1])
