import unittest
from datetime import datetime, timezone

from scripts.build_hobby_briefing import build as briefing
from scripts.hobby_coverage import require_nondegrading
from src.collect import parse_skaters, parse_team_games
from src.observed_lineups import collect as collect_lineups, extract_side
from src.matchups import build, parse_games, prior_day
from src.verified_coaches import coaching_for_slate


DAY = "2026-11-17"
SCOREBOARD = {"games": [
    {"id": 2026020001, "gameType": 2, "awayTeam": {"abbrev": "LAK"},
     "homeTeam": {"abbrev": "BOS"}, "gameState": "LIVE",
     "startTimeUTC": "2026-11-18T00:00:00Z"},
    {"id": 2026020002, "gameType": 2, "awayTeam": {"abbrev": "MTL"},
     "homeTeam": {"abbrev": "TOR"}, "gameState": "PRE",
     "startTimeUTC": "2026-11-18T03:00:00Z"},
]}
NOW = datetime(2026, 11, 18, 1, tzinfo=timezone.utc)


class FullHobbySlate(unittest.TestCase):
    def test_late_refresh_keeps_full_slate_but_default_remains_pregame(self):
        self.assertEqual(len(parse_games(SCOREBOARD, DAY, NOW)), 1)
        self.assertEqual(len(parse_games(SCOREBOARD, DAY, NOW, full_slate=True)), 2)
        later = NOW.replace(hour=4)
        self.assertFalse(parse_games(SCOREBOARD, DAY, later))
        self.assertEqual(len(parse_games(SCOREBOARD, DAY, later, full_slate=True)), 2)

    def test_same_day_stat_rows_excluded(self):
        skater = {"Player": "Example", "ID": "1", "Team": "LAK", "Opp": "BOS",
                  "Season": "2026-27", "Assists": "0", "Blocked Shots": "0",
                  "Goals": "0", "Shots": "3"}
        rows = [{**skater, "Date": date} for date in (DAY, prior_day(DAY))]
        self.assertEqual([r["date"] for r in parse_skaters(rows, "2026-27", prior_day(DAY))],
                         ["2026-11-16"])
        team = {"situation": "5on5", "iceTime": "2000", "season": "2026"}
        team.update(dict.fromkeys(("xGoalsFor", "xGoalsAgainst", "shotAttemptsFor", "shotAttemptsAgainst",
                                  "unblockedShotAttemptsFor", "unblockedShotAttemptsAgainst",
                                  "highDangerShotsFor", "highDangerShotsAgainst"), "1"))
        rows = [{**team, "gameId": str(index), "gameDate": date.replace("-", "")}
                for index, date in enumerate((DAY, prior_day(DAY)))]
        self.assertEqual([r["date"] for r in parse_team_games(rows, "LAK", "2026-27", prior_day(DAY))],
                         ["2026-11-16"])

    def test_assembly_retains_started_research_and_drops_started_shortlist(self):
        snapshot = {"schema_version": "mainer-collector-v1", "as_of": prior_day(DAY),
                    "teams": {}, "players": []}
        with self.assertRaisesRegex(ValueError, "prior-day"):
            build({**snapshot, "as_of": DAY}, SCOREBOARD, DAY, NOW, full_slate=True)
        research = build(snapshot, SCOREBOARD, DAY, NOW, full_slate=True)
        for row in research["games"]:
            row["data_status"] = "ready"
            team = row["game"]["away"]
            row["player_opportunities"][team] = [
                {"player": team + " skater", "market": "sog2", "l10_games": 10, "l10_hits": 7}]
        result = briefing(DAY, SCOREBOARD, research=research, strict_history=True,
                          generated_at=NOW.isoformat(), coaching_library={})
        self.assertEqual(result["quality"]["ready_research_matchups"], 2)
        slate = result["briefing"]
        self.assertEqual(slate["data_snapshot_as_of"], DAY)
        self.assertEqual(slate["historical_games_through"], prior_day(DAY))
        self.assertEqual(slate["games"][0]["player_opportunities"]["LAK"][0]["l10_hits"], 7)
        self.assertEqual([(p["game_index"], p["team"]) for p in slate["slate_shortlist"]],
                         [(1, "MTL")])

    def test_partial_coaching_keeps_only_dated_matching_teams(self):
        profile = dict.fromkeys(("name", "style", "commentary", "implication", "source_title"), "verified")
        profile["url"] = "https://www.nhl.com/news/example"
        library = {"reviewed_on": "2026-11-16", "teams": {
            "LAK": profile, "BOS": {**profile, "reviewed_on": "2026-11-01"}, "CHI": profile}}
        slate = briefing(DAY, SCOREBOARD, strict_history=True, coaching_library=library)["briefing"]
        self.assertEqual(set(slate["coaching_profiles"]["teams"]), {"LAK"})
        self.assertIsNone(coaching_for_slate(slate, library))

    def test_missing_special_teams_unit_does_not_discard_verified_line(self):
        fragment = "L1 #1 #2 #3 06:00 together at 5-on-5"
        issues = {}
        result = extract_side(fragment, {"1": "A", "2": "B", "3": "C"}, {}, [],
                              prior_day(DAY), "https://daily.hockey/example", unit_issues=issues)
        self.assertEqual(result["forwards"][0], ["A", "B", "C"])
        self.assertEqual(result["special_teams"], [[], [], [], []])
        self.assertIn("PP1", issues)
        self.assertIn("PK2", issues)

    def test_live_page_fallback_requires_the_exact_previous_game(self):
        slate = {"slate_date_eastern": DAY,
                 "games": [{"game": {"id": "2026020001", "away": "LAK", "home": "BOS"}}]}
        prior = "2026-11-14"
        roster = {"last_game_id": "2026020000", "last_game_date": prior, "last_game_skaters": [
            {"name": name, "sweaterNumber": jersey, "position": "F"}
            for jersey, name in enumerate(("A One", "B Two", "C Three"), 1)]}
        html = (f'<p>From the<!-- --> <a href="/games/2026020000/cgy-at-lak-{prior}">'
                'Sat, Nov 14<!-- --> game<!-- --> vs CGY</a>, grouped by time.</p>'
                '<p>L1 #1 #2 #3 6:00 together at 5-on-5</p>')
        rosters = {"LAK": roster, "BOS": {**roster, "last_game_id": "2026029999"}}
        data, audit = collect_lineups(slate, rosters,
                                      lambda url: html if url.endswith("/lines") else "<p>Live</p>",
                                      allow_partial_units=True)
        self.assertEqual(list(data["teams"]), ["LAK"])
        self.assertEqual(audit["team_page_fallback_teams"], ["LAK"])
        self.assertIn("BOS", audit["missing_teams"])

    def test_empty_official_slate_is_valid(self):
        result = briefing(DAY, {"games": []}, strict_history=True, coaching_library={})
        self.assertEqual(result["briefing"]["games"], [])

    def test_same_day_evidence_cannot_be_replaced_by_different_or_partial_evidence(self):
        old = briefing(DAY, SCOREBOARD)
        new = briefing(DAY, SCOREBOARD)
        old["briefing"]["games"][0]["away_team"]["l10"] = {"cf60": 0}
        new["briefing"]["games"][1]["away_team"]["l10"] = {"cf60": 60}
        with self.assertRaisesRegex(ValueError, "lost same-day evidence"):
            require_nondegrading(old, new)
        new["briefing"]["games"][0]["away_team"]["l10"] = {"cf60": 0}
        require_nondegrading(old, new)
        require_nondegrading(old, {**new, "slate_date_eastern": "2026-11-18"})

    def test_eastern_midnight_and_dst(self):
        fall = {"games": [{**SCOREBOARD["games"][0], "startTimeUTC": "2026-11-02T04:30:00Z"}]}
        self.assertEqual(len(parse_games(fall, "2026-11-01", NOW, full_slate=True)), 1)
        self.assertEqual(parse_games(fall, "2026-11-02", NOW, full_slate=True), [])
        spring = {"games": [{**SCOREBOARD["games"][0], "startTimeUTC": "2026-03-09T04:30:00Z"}]}
        self.assertEqual(len(parse_games(spring, "2026-03-09", NOW, full_slate=True)), 1)
