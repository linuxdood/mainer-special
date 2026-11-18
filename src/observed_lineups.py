"""Source-gated observed previous-game lines and PP/PK units from daily.hockey.

The web page is NOT an official projected lineup. It reports observed prior
game 5-on-5 combinations and PP/PK usage. Every name is resolved against the
NHL current roster using jersey number or surname+position, and any ambiguous
team is left unverified rather than guessed.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime
from html.parser import HTMLParser
import json
import re
from pathlib import Path

from src.collect import fetch
from src.daily_readiness import normalized_name


# Canonical club routes on the observed-lineup provider.
TEAM_SLUGS = dict(pair.split(":", 1) for pair in """
ANA:anaheim-ducks BOS:boston-bruins BUF:buffalo-sabres CAR:carolina-hurricanes
CBJ:columbus-blue-jackets CGY:calgary-flames CHI:chicago-blackhawks COL:colorado-avalanche
DAL:dallas-stars DET:detroit-red-wings EDM:edmonton-oilers FLA:florida-panthers
LAK:los-angeles-kings MIN:minnesota-wild MTL:montreal-canadiens NJD:new-jersey-devils
NSH:nashville-predators NYI:new-york-islanders NYR:new-york-rangers OTT:ottawa-senators
PHI:philadelphia-flyers PIT:pittsburgh-penguins SEA:seattle-kraken SJS:san-jose-sharks
STL:st-louis-blues TBL:tampa-bay-lightning TOR:toronto-maple-leafs UTA:utah-mammoth
VAN:vancouver-canucks VGK:vegas-golden-knights WPG:winnipeg-jets WSH:washington-capitals
""".split())


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden=0
        self.words=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):
            self.hidden+=1
    def handle_endtag(self,tag):
        if tag in ("script","style"):
            self.hidden=max(self.hidden-1,0)
    def handle_data(self,data):
        if not self.hidden and data.strip():
            self.words.append(data.strip())


def text_from_html(raw: str) -> str:
    p=VisibleText()
    p.feed(raw)
    return " ".join(p.words)


def _full_name(player: dict) -> str:
    first=player.get("firstName") or {}
    last=player.get("lastName") or {}
    if isinstance(first,dict):
        first=first.get("default", "")
    if isinstance(last,dict):
        last=last.get("default", "")
    return f"{first} {last}".strip()


def roster_map(roster: dict) -> tuple[dict,dict,list[str]]:
    jersey={}
    surnames={}
    players=[]
    if roster.get("last_game_skaters"):
        # Preferred authority for what actually dressed LAST game; active
        # current rosters may omit subsequently injured or reassigned skaters.
        full_names = {p["id"]: _full_name(p) for group in ("forwards", "defensemen")
                      for p in roster.get(group, []) if p.get("id") and _full_name(p)}
        skater_entries = []
        for p in roster["last_game_skaters"]:
            name = full_names.get(p.get("playerId"), p.get("name", ""))
            if name:
                skater_entries.append((p.get("position"), p, name, name.split()[-1]))
    else:
        skater_entries=[]
        for position,category in (("F","forwards"),("D","defensemen")):
            for item in roster.get(category,[]):
                last=item.get("lastName") or {}
                surname=last.get("default","") if isinstance(last,dict) else str(last)
                skater_entries.append((position,item,_full_name(item),surname))
    for position,item,name,last in skater_entries:
        sweater=item.get("sweaterNumber")
        if not name or sweater is None or position not in ("F","D"):
            continue
        key=str(sweater)
        if key in jersey:
            raise ValueError("Duplicate jersey number in official NHL team roster")
        players.append((name,key,normalized_name(last),position))
    # Two players may share an identical full display name (VAN: Elias
    # Pettersson at forward and defense). Jersey numbers keep them distinct.
    counts={}
    for name,*_ in players:
        norm=normalized_name(name)
        counts[norm]=counts.get(norm,0)+1
    for name,key,surname,position in players:
        label=f"{name} (#{key})" if counts[normalized_name(name)]>1 else name
        jersey[key]=label
        surnames.setdefault((surname,position),[]).append(label)
    goalie_names=[_full_name(x) for x in roster.get("goalies",[]) if _full_name(x)]
    return jersey,surnames,goalie_names

def observed_day(prefix: str, slate_date: str) -> str:
    matches=re.findall(
        r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),?\s+"
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})\s+(?:at|vs)\b",
        prefix,
    )
    if not matches:
        raise ValueError("Last completed game date missing from source")
    month,day=matches[-1]
    cutoff=date.fromisoformat(slate_date)
    year=cutoff.year
    result=datetime.strptime(f"{year}-{month}-{day}","%Y-%b-%d").date()
    # A December previous game is valid for a January slate; other
    # future-looking source rows must not silently roll back one year.
    if result>=cutoff:
        if cutoff.month==1 and result.month==12:
            result=datetime.strptime(f"{year-1}-{month}-{day}","%Y-%b-%d").date()
        else:
            raise ValueError("Source's observed game is not prior to slate")
    if (cutoff-result).days > 31:
        raise ValueError("Source observation too old for previous completed game")
    return result.isoformat()


def extract_side(fragment: str,jerseys:dict,surnames:dict,goalies:list[str],
                 observed: str, source_url: str, *, unit_issues=None) -> dict:
    def unit_by_number(label,expected,footer):
        match=re.search(
            r"\b"+re.escape(label)+r"\s+(.*?)\s+\d{1,2}:\d{2}\s+together at 5-on-5",
            fragment,re.S,
        )
        if not match:
            raise ValueError(f"Missing {label} 5v5 source row")
        nums=re.findall(r"#\s*(\d{1,3})\b",match.group(1))
        if len(nums)!=expected or any(n not in jerseys for n in nums):
            raise ValueError(f"{label}: jerseys could not be verified against NHL roster")
        names=[jerseys[n] for n in nums]
        if len(set(names))!=expected:
            raise ValueError(f"{label}: duplicate player")
        return names
    def collect_unit(label, parser):
        try:
            return parser()
        except ValueError as error:
            if unit_issues is None:
                raise
            unit_issues[label] = str(error)
            return []

    forwards = [collect_unit(f"L{i}", lambda: unit_by_number(f"L{i}", 3, "")) for i in range(1, 5)]
    defense = [collect_unit(f"D{i}", lambda: unit_by_number(f"D{i}", 2, "")) for i in range(1, 4)]

    def special_unit(group, index, count):
        label = f"{group}{index}"
        suffix = "on the power play" if group == "PP" else "killing penalties"
        match = re.search(r"\b" + group + r"\s*" + str(index) + r"\s+(.*?)\s+\d{1,2}:\d{2}\s+together\s+"
                          + suffix, fragment, re.S)
        if not match:
            raise ValueError(f"{label}: observation row missing")
        pairs = re.findall(r"([\wÀ-ÿ’'.-]+)\s+([LCRD])(?=\s|$)", match.group(1))
        if len(pairs) != count:
            raise ValueError(f"{label}: expected {count} explicit player/position roles")
        names = []
        for surname, position in pairs:
            key = (normalized_name(surname), "D" if position == "D" else "F")
            possible = surnames.get(key, [])
            if len(possible) != 1:
                raise ValueError(f"{label}: unresolved surname/role {surname}/{position}")
            names.append(possible[0])
        if len(set(names)) != count:
            raise ValueError(f"{label}: duplicate personnel")
        return names

    units = [collect_unit(f"{group}{index}", lambda: special_unit(group, index, count))
             for group, count in (("PP", 5), ("PK", 4)) for index in (1, 2)]
    if not any(forwards + defense + units):
        raise ValueError("No independently verified lineup or special-teams unit")
    return {
        "forwards":forwards,
        "defense":defense,
        "goalies":goalies[:2],
        "special_teams":units,
        "special_teams_evidence":{
            "scope":"observed_previous_game",
            "observed_date":observed,
            "source_title":"Lines from last game: 5v5, power play and penalty kill",
            "source_url":source_url,
            "note":"Observed in the previous completed game; not tonight's confirmed units.",
        },
        "lineup_evidence":{
            "scope":"observed_previous_game",
            "observed_date":observed,
            "source_url":source_url,
        },
    }


def parse_game(html: str,game:dict,rosters:dict,slate_date:str) -> dict:
    content=text_from_html(html)
    start=content.find("Lines from last game")
    end=content.find("Behind the bench",start+1)
    if start<0 or end<0:
        raise ValueError("Game preview missing complete last-game lines section")
    content=content[start:end]
    anchors=[m.start() for m in re.finditer(r"\bLW C RW\b",content)]
    if len(anchors)!=2:
        raise ValueError("Expected exactly two source team lineup sections")
    teams=(game["away"],game["home"])
    output={}
    for i,code in enumerate(teams):
        if code not in rosters or not rosters[code].get("forwards"):
            raise ValueError(f"{code}: no independently verified NHL roster")
        jerseys,surnames,goalies=roster_map(rosters[code])
        before=content[:anchors[i]]
        obs=observed_day(before[-100:],slate_date)
        official_prior=rosters[code].get("last_game_date")
        if official_prior and obs!=official_prior:
            raise ValueError(f"{code}: page observation date disagrees with verified NHL last game")
        fragment=content[anchors[i]:anchors[i+1] if i==0 else len(content)]
        output[code]=extract_side(fragment,jerseys,surnames,goalies,obs,
           f"https://daily.hockey/games/{game['id']}/{game['away'].lower()}-at-{game['home'].lower()}-{slate_date}")
    return output


def parse_game_partial(html: str, game: dict, rosters: dict,
                       slate_date: str, *, allow_partial_units=False) -> tuple[dict, dict]:
    """Retain independently validated team observations if the other side fails.

    Never infer an incomplete team's lineup from its opponent's evidence.
    Structural page failures still invalidate both teams.
    """
    content = text_from_html(html)
    start = content.find("Lines from last game")
    end = content.find("Behind the bench", start + 1)
    if start < 0 or end < 0:
        raise ValueError("Game preview missing complete last-game lines section")
    content = content[start:end]
    anchors = [m.start() for m in re.finditer(r"\bLW C RW\b", content)]
    if len(anchors) != 2:
        raise ValueError("Expected exactly two source team lineup sections")
    teams = (game["away"], game["home"])
    output, problems = {}, {}
    source_url = (f"https://daily.hockey/games/{game['id']}/"
                  f"{teams[0].lower()}-at-{teams[1].lower()}-{slate_date}")
    for index, code in enumerate(teams):
        try:
            roster = rosters.get(code) or {}
            if not roster.get("forwards"):
                raise ValueError("no independently verified NHL roster")
            jerseys, surnames, goalies = roster_map(roster)
            observed = observed_day(content[:anchors[index]][-100:], slate_date)
            prior = roster.get("last_game_date")
            if allow_partial_units and not prior:
                raise ValueError("Official NHL previous game could not be reconciled")
            if prior and observed != prior:
                raise ValueError("observed date disagrees with official NHL last game")
            fragment = content[anchors[index]:anchors[index + 1]
                               if index == 0 else len(content)]
            unit_issues = {} if allow_partial_units else None
            output[code] = extract_side(fragment, jerseys, surnames, goalies,
                                        observed, source_url, unit_issues=unit_issues)
            if unit_issues:
                problems.update({f"{code}/{unit}": problem for unit, problem in unit_issues.items()})
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            problems[code] = f"{type(exc).__name__}: {str(exc)[:180]}"
    return output, problems


def parse_team_lines(html: str, roster: dict, day: str, source_url: str) -> tuple[dict, dict]:
    """Use the team Lines page only if its observation is the official prior game."""
    prior = roster.get("last_game_date")
    game_id = str(roster.get("last_game_id") or "")
    if not prior or not game_id.isdigit() or not roster.get("last_game_skaters"):
        raise ValueError("Official NHL previous game could not be reconciled")
    # Remove server-rendered text boundaries before matching the observation link.
    html = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    # Bind the source date to its specific linked game, not another date in the page.
    link = re.search(r'From the\s*<a\b[^>]*href=["\'](/games/\d+/[^"\']+)["\'][^>]*>(.*?)</a>',
                     html, re.I | re.S)
    if not link or not link[1].startswith(f"/games/{game_id}/") or not link[1].endswith(f"-{prior}"):
        raise ValueError("Team Lines observation does not link to official NHL previous game")
    date_text = re.sub(r"\bgame\s+(?=(?:at|vs)\b)", "", text_from_html(link[2]))
    if observed_day(date_text, day) != prior:
        raise ValueError("Team Lines observation date disagrees with official NHL last game")
    fragment = text_from_html(html[link.end():]).split("Chemistry web", 1)[0]
    jerseys, surnames, goalies = roster_map(roster)
    issues = {}
    entry = extract_side(fragment, jerseys, surnames, goalies, prior, source_url, unit_issues=issues)
    return entry, issues


def source_issue_type(detail: str) -> str:
    """Categorize missing observations without inferring skater identities."""
    detail=str(detail)
    if "5v5 source row" in detail:
        return "missing_observed_5v5_line"
    if "observation row missing" in detail:
        return "special_team_unit_not_observed"
    if "expected 4 explicit player/position roles" in detail:
        return "penalty_kill_skater_count_unverified"
    if "expected 5 explicit player/position roles" in detail:
        return "power_play_skater_count_unverified"
    if "unresolved surname/role" in detail:
        return "official_last_game_player_identity_unresolved"
    if "observation date" in detail or "observed game" in detail or "Last completed game date" in detail:
        return "observation_date_unverified"
    if "roster" in detail or "jersey" in detail:
        return "official_roster_identity_unverified"
    if "complete last-game lines section" in detail or "two source team" in detail:
        return "source_page_structure_unavailable"
    return "source_parse_unverified"


def collect(slate:dict,rosters:dict,getter=None, *, allow_partial_units=False) -> tuple[dict,dict]:
    get=getter or (lambda url: fetch(url).decode("utf-8"))
    day=slate.get("slate_date_eastern","")
    teams={}
    problems={}
    source_urls=[]
    disqualified=set()
    for record in slate.get("games",[]):
        game=record["game"]
        url=f"https://daily.hockey/games/{game['id']}/{game['away'].lower()}-at-{game['home'].lower()}-{day}"
        try:
            items, team_issues = parse_game_partial(get(url), game, rosters, day, allow_partial_units=allow_partial_units)
            for code,entry in items.items():
                if code in teams or code in disqualified:
                    problems[code] = "duplicate team observation across matchups"
                    teams.pop(code, None)
                    disqualified.add(code)
                else:
                    teams[code] = entry
            problems.update(team_issues)
            if items:
                source_urls.append(url)
        except Exception as exc:
            problems[f"{game['away']}@{game['home']}"]=f"{type(exc).__name__}: {exc}"[:250]
    matchup_source_count = len(source_urls)
    expected = {record["game"][side] for record in slate.get("games", []) for side in ("away", "home")}
    fallback_teams = []
    if allow_partial_units:
        # Live matchup pages remove the pregame section. The team page still
        # carries dated observations and is accepted only for the exact prior game.
        for code in sorted(expected - set(teams) - disqualified):
            if code not in TEAM_SLUGS:
                continue
            url = f"https://daily.hockey/teams/{TEAM_SLUGS[code]}/lines"
            try:
                entry, issues = parse_team_lines(get(url), rosters.get(code, {}), day, url)
                teams[code] = entry
                fallback_teams.append(code)
                source_urls.append(url)
                problems.update({f"{code}/{unit}": problem for unit, problem in issues.items()})
            except Exception as exc:
                problems[f"{code}/team_lines"] = f"{type(exc).__name__}: {exc}"[:250]
    return ({
        "as_of":day,
        "published_date":day,
        "status":"observed_previous_game",
        "source":{
            "title":"Previous-game observed line combinations",
            "publisher":"daily.hockey",
            "url":source_urls[0] if source_urls else "",
        },
        "notes":"5v5 and special-teams groupings observed in the most recent completed game, not projected or confirmed for the upcoming game. Goalies shown are current NHL roster members, not confirmed starters.",
        "teams":teams,
    },{"as_of":day,"games_covered":matchup_source_count,"team_count":len(teams),
       "expected_teams":sorted(expected),
       "team_page_fallback_teams":fallback_teams,
       "verified_teams":sorted(teams),
       "missing_teams":sorted(expected - set(teams)),
       "issues":problems,
       "issue_types":{key:source_issue_type(problem) for key,problem in problems.items()},
       "source_urls":source_urls})


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--slate",required=True)
    ap.add_argument("--rosters",required=True)
    ap.add_argument("--output",default="dist/observed_lineups.json")
    ap.add_argument("--audit-output",default="dist/observed_lineups_audit.json")
    ap.add_argument("--merge-into",help="Optional existing slate JSON to enrich with sourced observed lines")
    args=ap.parse_args()
    slate=json.loads(Path(args.slate).read_text(encoding="utf-8"))
    rosters=json.loads(Path(args.rosters).read_text(encoding="utf-8"))
    output,audit=collect(slate,rosters)
    for name,value in ((args.output,output),(args.audit_output,audit)):
        target=Path(name)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if args.merge_into:
        target=Path(args.merge_into)
        merged=json.loads(target.read_text(encoding="utf-8"))
        merged["lineup_profiles"]=output
        target.write_text(json.dumps(merged,ensure_ascii=False,separators=(",", ":")),encoding="utf-8")
    print(json.dumps(audit))


if __name__=="__main__":
    main()
