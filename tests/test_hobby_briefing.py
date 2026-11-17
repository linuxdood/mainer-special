"""Daily hobby feed must accept sourced partial research but never wrong slate."""
import unittest
from datetime import datetime, timezone
from scripts.build_hobby_briefing import build, SCHEMA
from src.render_matchups import render


DAY="2026-11-17"
STAMP="2026-11-17T16:00:00+00:00"
START="2026-11-17T23:00:00Z"


def source(games=None):
    return {"games": ([{"id":2026020301,"gameType":2,"startTimeUTC":START,
        "gameState":"FUT","awayTeam":{"abbrev":"ANA"},"homeTeam":{"abbrev":"BOS"}}]
        if games is None else games)}


class HobbyBriefingTests(unittest.TestCase):
    def test_partial_slate_is_usable_without_verified_players_or_units(self):
        data=build(DAY,source(),generated_at=STAMP)
        self.assertEqual(data["schema_version"],SCHEMA)
        self.assertEqual(data["quality"]["schedule"],"official_nhl")
        self.assertEqual(data["quality"]["research_matchups_used"],0)
        brief=data["briefing"]
        self.assertTrue(brief["hobby_release"])
        self.assertFalse(brief["publication_ready"])
        self.assertEqual(brief["games_upcoming"],1)
        self.assertEqual(brief["games"][0]["player_opportunities"],{"ANA":[],"BOS":[]})
        html=render(brief)
        self.assertIn("HOBBY BRIEFING",html)
        self.assertIn('id="section-slate"',html)
        self.assertIn('id="lineups"',html)

    def test_research_only_used_when_date_and_matchup_identical(self):
        from scripts.build_hobby_briefing import build
        research={"schema_version":"mainer-matchups-v1","slate_date_eastern":DAY,
                  "data_snapshot_as_of":DAY,"slate_shortlist":[],
                  "games":[{"game":{"id":2026020301,"away":"ANA","home":"BOS",
                        "start_utc":START},
                        "data_status":"ready",
                        "player_opportunities":{"ANA":[{"player":"Example"}],"BOS":[]},
                        "away_team":{"l10":{"cf60":50}}}]}
        # The official games parser emits an ISO offset timestamp; match exactly.
        generated=build(DAY,source(),generated_at=STAMP)
        research["games"][0]["game"]["start_utc"]=generated["briefing"]["games"][0]["game"]["start_utc"]
        result=build(DAY,source(),research=research,generated_at=STAMP)
        self.assertEqual(result["quality"]["research_matchups_used"],1)
        self.assertEqual(result["briefing"]["games"][0]["away_team"]["l10"]["cf60"],50)
        wrong=dict(research)
        wrong["slate_date_eastern"]="2026-11-16"
        self.assertEqual(build(DAY,source(),research=wrong,generated_at=STAMP)["quality"]["research_matchups_used"],0)
        wrong2={**research,"games":[{**research["games"][0],
                     "game":{**research["games"][0]["game"],"away":"NYR"}}]}
        self.assertEqual(build(DAY,source(),research=wrong2,generated_at=STAMP)["quality"]["research_matchups_used"],0)

    def test_no_game_day_is_valid(self):
        result=build(DAY,source([]),generated_at=STAMP)
        self.assertEqual(result["briefing"]["games_upcoming"],0)
        self.assertEqual(result["briefing"]["games"],[])

    def test_duplicate_team_malformed_scoreboard_fails(self):
        games=source()["games"]
        with self.assertRaises(ValueError):
            build(DAY,{"games":games+games},generated_at=STAMP)

    def test_hobby_shell_keeps_strict_verified_source_path_distinct(self):
        data=build(DAY,source(),generated_at=STAMP)["briefing"]
        html=render(data,live_feed_url="/api/hobby/current",hobby_mode=True)
        self.assertIn("const HOBBY_MODE=true;",html)
        self.assertIn("mainer-hobby-briefing-v1",html)
        strict=render(data,live_feed_url="/api/briefing/current")
        self.assertIn("const HOBBY_MODE=false;",strict)
        self.assertIn("mainer-verified-briefing-v1",strict)


if __name__=="__main__":
    unittest.main()
