"""Turn a pasted draft thread into data/<season>/draft.csv (and exclusives.csv).

Usage:  python parse_draft.py SEASON DRAFT.txt [EXCLUSIVES.txt]

DRAFT.txt is the draft as copied from the WIS forum:
    Round 1
    Team	Pick
    New York Yankees via PHI	Babe Ruth, OF
    Boston Red Sox	Tris Speakers, OF
    ...
Forum clutter (post dates, "crazyjoe02", "Posts:", notes) is ignored, a team and
its pick may be on one line or two, and slots that only hold a deadline
("4PM 11/1") are skipped. "X via ABC" means X made the pick with ABC's slot.

EXCLUSIVES.txt lists players a team kept without drafting them:
    National League
    Boston Braves - FINAL (23)
    1B George Sisler
    ...
Player names are corrected to the spelling used in the stats where a fix is
listed in NAME_FIXES below; names the stats don't have are reported.
"""
import csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
sys.path.insert(0, HERE)
from parse_standings import clean_name, eras_for  # noqa: E402

# Draft-thread spelling -> spelling in the WIS stats
NAME_FIXES = {
    "Tris Speakers": "Tris Speaker",
    "Heine Groh": "Heinie Groh",
    "Jeff Pffeffer": "Jeff Pfeffer",
    "Frank MIller": "Frank Miller",
    "Jim Bagby, Sr.": "Jim Bagby Sr.",
    "Sweetbread Bailey": "Sweetbreads Bailey",
    "Marv Goodwill": "Marv Goodwin",
    "Chuck Gandil": "Chick Gandil",
    "Greasy Neal": "Greasy Neale",
    "Bevo LeBourveau": "Bevo Lebourveau",
    "Nig Clark": "Nig Clarke",
    "Howie Caton": "Howdy Caton",
    "Timmy Hendryx": "Tim Hendryx",
    "Bill Haefnner": "Bill Haeffner",
    "Bob Fothergil": "Bob Fothergill",
    "Curley Ogden": "Curly Ogden",
    "Wid Mathews": "Wid Matthews",
    "Sarge Connelly": "Sarge Connally",
    "Johhny Grabowski": "Johnny Grabowski",
    "Jim Bagby": "Jim Bagby Jr.",
    "Lefty Wllis": "Lefty Willis",
    "Freddy Maguire": "Freddie Maguire",
    "Casper Aspjornsen": "Casper Asbjornson",
    "Jo-Jo Moore": "Jo-jo Moore",
    "Jo-Jo White": "Jo-jo White",
    "Jo-Jo Morrissey": "Jo-jo Morrissey",
    "Lew Krausse, Sr": "Lew Krausse Sr.",
    "School Boy Rowe": "Schoolboy Rowe",
    "Eldon Auker": "Elden Auker",
    "Taylor Douhit": "Taylor Douthit",
    "Aguie Galan": "Augie Galan",
    "Harlond Cliff": "Harlond Clift",
    "Rip Radcliffe": "Rip Radcliff",
    "Johnny Fredrick": "Johnny Frederick",
    "LeRoy Herrmann": "Leroy Herrmann",
    "Joe DiMaggio": "Joe Dimaggio",
    "Randy Gumpbert": "Randy Gumpert",
    "Birbie Tebbetts": "Birdie Tebbetts",
    "George Myer": "Buddy Myer",
    "Emmerson Dickman": "Emerson Dickman",
    "Frank Frankhouse": "Fred Frankhouse",
    "Maurice Van Robays": "Maurice Vanrobays",
    "Marv Bruer": "Marv Breuer",
    "Nick Strincivich": "Nick Strincevich",
    "Phil Rizutto": "Phil Rizzuto",
    "Early Winn": "Early Wynn",
    "Johnny Beazly": "Johnny Beazley",
    "Clyde Klutz": "Clyde Kluttz",
    "Harry Breechen": "Harry Brecheen",
    "Paul O'Day": "Paul O'Dea",
    "Frank Coleman": "Frank Colman",
    "Al Gettei": "Al Gettel",
    "Ken Holcomb": "Ken Holcombe",
    "Jim Bagby Jr": "Jim Bagby Jr.",
    "Ty LaForest": "Ty Laforest",
    "Earl Torgenson": "Earl Torgeson",
    "Stan Rojeck": "Stan Rojek",
    "Lenny Merullo": "Lennie Merullo",
    "Earl Harriest": "Earl Harrist",
    "Larry Dolby": "Larry Doby",
    "Al Dark": "Alvin Dark",
    "Ron Smalley": "Roy Smalley",
    "Del Crandell": "Del Crandall",
    "MIckey Mantle": "Mickey Mantle",
    "Clem LaBine": "Clem Labine",
    "Chet Nichols Jr": "Chet Nichols Jr.",
    "Ebba St Claire": "Ebba St. Claire",
    "Lew Burdet": "Lew Burdette",
    "Willie Miranda": "Willy Miranda",
    "Ray Jablonsky": "Ray Jablonski",
    "Johnny O’Brien": "Johnny O'Brien",
    "Nelson Burbink": "Nelson Burbrink",
    "Jose Valdevisio": "Jose Valdivielso",
    "Norm Sierbern": "Norm Siebern",
    "Hal R. Smith": "Hal Smith #2",
    "Don Blassingame": "Don Blasingame",
    "Mike Forniels": "Mike Fornieles",
    "Félix Mantilla": "Felix Mantilla",
    "Chico Fernadnez": "Chico Fernandez",
    "Juan Pizzaro": "Juan Pizarro",
    "Rus Nixon": "Russ Nixon",
    "Ryan Duren": "Ryne Duren",
    "Roman Meijas": "Roman Mejias",
    "Wille McCovey": "Willie McCovey",
    "Ken Hadley": "Kent Hadley",
    "Pumsie Green": "Pumpsie Green",
    "John Blanchard": "Johnny Blanchard",
    "Mike de la Hoz": "Mike Dela Hoz",
    "Dick LeMay": "Dick Lemay",
    "Lew Krausse Jr": "Lew Krausse Jr.",
    "Bill Freehand": "Bill Freehan",
    "Jimmy Wynn": "Jim Wynn",
    "Vic Davilillo": "Vic Davalillo",
    "Al Weise": "Al Weis",
    "Mel Stottlemyre": "Mel Stottlemyre Sr.",
    "Chariey Smith": "Charley Smith",
    "Glen Beckert": "Glenn Beckert",
    "Phil Neikro": "Phil Niekro",
    "Jim Lefebevre": "Jim Lefebvre",
    "JC Martin": "J.C. Martin",
    "Bill Mazeroskim": "Bill Mazeroski",
    "Gene Tennace": "Gene Tenace",
    "Bob D. Johnson": "Bob Johnson #3",
    "Jim Shellenbach": "Jim Shellenback",
    "MIlt Wilcox": "Milt Wilcox",
    "Garry Jesdat": "Garry Jestadt",
    "Mickey O'Neill": "Mickey O'Neil",
}
# Old/real-life codes people write in "via" notes -> this league's code for that season
VIA_FIXES = {"CLE": "CLV", "NY1": "NYG", "SLB": "BAL", "WSH": "WAS", "WSA": "WAS", "SFG": "SFO",
             "SEA": "SEP", "CBS": "CHW", "CLV": "CLE"}

POS = r"(P|C|1B|2B|3B|SS|LF|CF|RF|OF|DH|IF|UT)"


def team_abbr(name, season, eras):
    wanted = clean_name(re.sub(r"\s*-\s*FINAL.*$", "", name).strip())
    active = eras_for(season, eras)
    match = [e for e in active if e["FranchiseName"].lower() == wanted]
    if not match:
        fids = {e["FranchiseID"] for e in eras if e["FranchiseName"].lower() == wanted}
        match = [e for e in active if e["FranchiseID"] in fids]
    return match[0] if len(match) == 1 else None


def via_abbr(code, season, eras):
    code = code.strip().upper()
    active = {e["Abbr"] for e in eras_for(season, eras)}
    if code in active:
        return code
    fixed = VIA_FIXES.get(code, code)
    return fixed if fixed in active else code


POS_FIX = {"SP": "P", "RP": "P"}


def split_pick(text):
    """'Babe Ruth, OF' / 'Ivy Griffin,1B' / 'Lefty Leifield. P' / 'Albie Pearson OF' /
    'P Chubby Dean' / 'Gary Nolan, SP' / 'Butch Nieman,' -> (name, pos)."""
    t = text.strip()
    pos_any = r"(P|C|1B|2B|3B|SS|LF|CF|RF|OF|DH|IF|UT|SP|RP)"
    m = (re.match(rf"^([A-Z][^\t]*?)\s*[,.]?\s+{pos_any}\s*$", t, re.I)
         or re.match(rf"^([A-Z][^\t]*?)[,.]\s*{pos_any}\s*$", t, re.I))
    if m:
        name, pos = m.group(1).strip(), m.group(2).upper()
    else:
        m = re.match(rf"^{pos_any}\s+([A-Z][a-z].*?[a-z.])\s*$", t)
        if m:
            name, pos = m.group(2).strip(), m.group(1).upper()
        else:
            m = re.match(r"^([A-Z][a-z'.]+(?: [A-Z][A-Za-z'.]+)+),$", t)
            if not m:
                return None
            name, pos = m.group(1), ""
    name = re.sub(r"^LAST PICK\s+", "", name.rstrip(",. "), flags=re.I)
    if len(name.split()) < 2 or re.search(r"\d|\b(via|PM|AM)\b", name):
        return None
    name = NAME_FIXES.get(name, name)
    return name, POS_FIX.get(pos, pos)


def known_names(season):
    names = set()
    for f in ("batting.csv", "pitching.csv"):
        p = os.path.join(DATA, str(season), f)
        if os.path.exists(p):
            for r in csv.DictReader(open(p, encoding="utf-8")):
                last, _, first = r["Player"].partition(",")
                mark = re.search(r"\s*(#\d+)$", first)
                names.add(f"{first[:mark.start()].strip()} {last.strip()} {mark.group(1)}" if mark
                          else f"{first.strip()} {last.strip()}".strip())
    return names


def main(season, draft_path, excl_path=None):
    season = int(season)
    eras = list(csv.DictReader(open(os.path.join(DATA, "franchises.csv"), encoding="utf-8")))
    team_names = sorted({e["FranchiseName"] for e in eras} | {"New York Giants"}, key=len, reverse=True)
    picks, problems = [], []
    rnd, pick_no, pending_team = None, 0, None
    for raw in open(draft_path, encoding="utf-8"):
        line = raw.strip()
        m = re.match(r"^Round\s+(\d+)", line)
        if m:
            rnd, pick_no, pending_team = int(m.group(1)), 0, None
            continue
        if rnd is None or not line or line.startswith("Team") or line.startswith("**") \
                or re.search(r"\(edited\)|^Posts:|Hall of Famer|^crazyjoe02$", line):
            continue
        line = line.replace("{", "(").replace("}", ")")
        if line.count("(") > line.count(")"):                       # "(BullMoose via CIN"
            line = re.sub(r"\(([^()]*?)(\s+via\b|$)", r"(\1)\2", line, count=1)
        line = re.sub(r"(\bvia\s+[A-Z0-9]{2,3}(?:\s*,\s*[A-Z0-9]{2,3})*)\)\s*$", r"\1", line)  # "via SLB, NYY)"
        line = line.rstrip(" .")                                       # "(owner)."
        if not line:
            continue
        parts = [p for p in re.split(r"\t+", line) if p.strip()]
        team_txt, pick_txt = (parts[0], parts[1] if len(parts) > 1 else None)
        if pending_team and len(parts) == 1 and split_pick(parts[0]):
            team_txt, pick_txt = pending_team, parts[0]          # team on the line before
        pending_team = None
        tm = re.match(r"^(.*?)(?:\s+via\s+([A-Z0-9]{2,3}(?:\s*,\s*[A-Z0-9]{2,3})*))?\s*$",
                      re.sub(r"\s*\([^)]*\)", "", team_txt).strip())       # drop "(owner)"
        if not tm or not team_abbr(tm.group(1), season, eras):
            problems.append(f"round {rnd}: skipped '{line}'")
            continue
        if pick_txt is None:
            pending_team = team_txt                              # pick follows on the next line
            continue
        sp = split_pick(pick_txt)
        if not sp:
            continue                                             # deadline note, no pick made
        if any(p_["Player"] == sp[0] for p_ in picks):
            continue                                             # same pick listed again later in the thread
        pick_no += 1
        team = team_abbr(tm.group(1), season, eras)
        picks.append({"Season": season, "Round": rnd, "Pick": pick_no, "TeamAbbr": team["Abbr"],
                      "Via": ", ".join(via_abbr(v, season, eras) for v in tm.group(2).split(","))
                             if tm.group(2) else "",
                      "Player": sp[0], "Pos": sp[1]})

    excl = []
    if excl_path:
        league, team = "", None
        for raw in open(excl_path, encoding="utf-8"):
            line = raw.strip()
            if not line or line == "Exclusives":
                continue
            if line in ("National League", "American League"):
                league = "NL" if line.startswith("National") else "AL"
                continue
            m = re.match(rf"^{POS}\s+(.+)$", line)
            if m and team:
                name = NAME_FIXES.get(m.group(2).strip(), m.group(2).strip())
                excl.append({"Season": season, "League": league, "TeamAbbr": team["Abbr"],
                             "Pos": m.group(1), "Player": name})
                continue
            team = team_abbr(line, season, eras)
            if not team:
                problems.append(f"exclusives: skipped '{line}'")

    # Same-name players told apart in data/player_splits.csv (e.g. "Sam Jones" 1919 CLV -> Sad Sam Jones)
    sp_path = os.path.join(DATA, "player_splits.csv")
    if os.path.exists(sp_path):
        splits = {(int(r["Season"]), r["Team"], r["Player"]): r["NewName"]
                  for r in csv.DictReader(open(sp_path, encoding="utf-8"))}
        for r in picks + excl:
            first, _, last = r["Player"].rpartition(" ")
            new = splits.get((season, r["TeamAbbr"], f"{last}, {first}"))
            if new:
                l, _, f_ = new.partition(",")
                mark = re.search(r"\s*(#\d+)$", f_)
                r["Player"] = (f"{f_[:mark.start()].strip()} {l.strip()} {mark.group(1)}" if mark
                               else f"{f_.strip()} {l.strip()}")

    d = os.path.join(DATA, str(season))
    with open(os.path.join(d, "draft.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Season", "Round", "Pick", "TeamAbbr", "Via", "Player", "Pos"])
        w.writeheader(); w.writerows(picks)
    print(f"wrote data/{season}/draft.csv ({len(picks)} picks, {max((p['Round'] for p in picks), default=0)} rounds)")
    if excl:
        with open(os.path.join(d, "exclusives.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["Season", "League", "TeamAbbr", "Pos", "Player"])
            w.writeheader(); w.writerows(excl)
        print(f"wrote data/{season}/exclusives.csv ({len(excl)} players)")

    names = known_names(season)
    for r in picks + excl:
        if r["Player"] not in names:
            problems.append(f"no {season} stats for '{r['Player']}' ({r['TeamAbbr']})")
    for p in problems:
        print("CHECK:", p)


if __name__ == "__main__":
    main(*sys.argv[1:])
