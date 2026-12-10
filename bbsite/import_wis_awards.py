"""Write data/<season>/awards.csv from a WhatIfSports awards download.

Usage:  python import_wis_awards.py RewriteHistoryII_awards_1919-1971.csv
        python build.py

Input columns: Season,Award,League,Pos,Player,WISTeam, one row per award winner,
as collected from the WIS awards pages (awards.asp?lid=...). Award codes:
MVP, CY (Cy Young), ROY, FM (Fireman), SS (Silver Slugger), GG (Gold Glove).
WIS lists winners only for finished seasons (written as Rank 1); when it lists
several players for a voting award (e.g. the top five), they are ranked in the
order WIS shows them.
Team names are matched to franchises the same way as parse_standings.py.
"""
import csv, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
sys.path.insert(0, HERE)
from parse_standings import clean_name, eras_for  # noqa: E402

AWARD = {"MVP": "MVP", "CY": "Cy Young", "ROY": "Rookie of the Year", "FM": "Fireman",
         "SS": "Silver Slugger", "GG": "Gold Glove"}
COLS = ["Season", "League", "Award", "Rank", "Pos", "Player", "Team"]


def main(path):
    eras = list(csv.DictReader(open(os.path.join(DATA, "franchises.csv"), encoding="utf-8")))
    problems, out = set(), defaultdict(list)
    splits = {}
    sp_path = os.path.join(DATA, "player_splits.csv")
    if os.path.exists(sp_path):
        for r in csv.DictReader(open(sp_path, encoding="utf-8")):
            splits[(int(r["Season"]), r["Team"], r["Player"])] = r["NewName"]
    rank_seen = defaultdict(int)
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        season = int(r["Season"])
        wanted = clean_name(re.sub(r"\s*\([^)]*\)\s*$", "", r["WISTeam"]))
        active = eras_for(season, eras)
        match = [e for e in active if e["FranchiseName"].lower() == wanted]
        if not match:
            fids = {e["FranchiseID"] for e in eras if e["FranchiseName"].lower() == wanted}
            match = [e for e in active if e["FranchiseID"] in fids]
        if len(match) != 1:
            problems.add(f"{season}: no franchise matches WIS team '{r['WISTeam']}'")
            continue
        player = re.sub(r"\s*\([^)]*\)\s*$", "", r["Player"]).strip()   # drop (P)/(AAA) tags
        # same-name players told apart in data/player_splits.csv ("Last, First" -> new name)
        last_first = f"{player.rsplit(' ', 1)[-1]}, {player.rsplit(' ', 1)[0]}" if " " in player else player
        new = splits.get((season, match[0]["Abbr"], last_first))
        if new:
            l, _, f = new.partition(",")
            mark = re.search(r"\s*(#\d+)$", f)
            player = (f"{f[:mark.start()].strip()} {l.strip()} {mark.group(1)}" if mark
                      else f"{f.strip()} {l.strip()}")
        award = AWARD.get(r["Award"], r["Award"])
        rank = 1
        if award in ("MVP", "Cy Young", "Rookie of the Year", "Fireman"):
            rank_seen[(season, award, r["League"])] += 1
            rank = rank_seen[(season, award, r["League"])]
        out[season].append({"Season": season, "League": r["League"], "Award": award,
                            "Rank": rank, "Pos": r["Pos"], "Player": player, "Team": match[0]["Abbr"]})
    for season, rows in sorted(out.items()):
        with open(os.path.join(DATA, str(season), "awards.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            w.writerows(rows)
    print(f"awards: {sum(len(v) for v in out.values())} winners in {len(out)} seasons")
    for p in sorted(problems):
        print("CHECK:", p)


if __name__ == "__main__":
    main(sys.argv[1])
