import unittest
from datetime import datetime,timezone
from src.matchups import parse_games, build, choose_players, percent_rank, classify_for_shots, assess_matchup, classify_interest, screen_player_evidence

def game(state="FUT",when="2026-11-16T01:00:00Z",gid=2026020327):
    return {"id":gid,"gameType":2,"gameState":state,"startTimeUTC":when,
            "awayTeam":{"abbrev":"EDM"},"homeTeam":{"abbrev":"PHI"},
            "venue":{"default":"Wells Fargo Center"}}

def window(n):
    return {"games":n,"xgf60":3.2,"xga60":2.9,"cf60":67.0,"ca60":69.0,
            "ff60":50.0,"fa60":48.0,"hdf60":12.0,"hda60":11.0}

def snapshot():
    return {"schema_version":"mainer-collector-v1","as_of":"2026-11-15",
            "teams":{"EDM":{"l5":window(5),"l10":window(10),"last_date":"2026-11-14"},
                     "PHI":{"l5":window(5),"l10":window(10),"last_date":"2026-11-14"}},
            "players":[{"player":"Demo Player","source_player_id":"1","latest_team":"EDM",
                        "l5":{"sog2":{"hits":4,"games":5}},
                        "l10":{"sog2":{"hits":7,"games":10}}}]}
class MatchupTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,11,15,18,0,tzinfo=timezone.utc)

    def test_date_uses_eastern_not_utc(self):
        schedule={"games":[game("FUT","2026-11-16T01:00:00Z")]}
        found=parse_games(schedule,"2026-11-15",self.now)
        self.assertEqual(len(found),1)
        self.assertIn("2026-11-15",found[0]["start_eastern"])

    def test_live_final_and_past_excluded(self):
        schedule={"games":[game("LIVE"),game("FINAL"),game("FUT","2026-11-15T17:00:00Z")]}
        self.assertEqual(parse_games(schedule,"2026-11-15",self.now),[])

    def test_future_games_screened_and_zero_otherwise(self):
        feed=build(snapshot(),{"games":[game()]},"2026-11-15",self.now)
        self.assertEqual(feed["games_upcoming"],1)
        m=feed["games"][0]
        self.assertEqual(m["data_status"],"ready")
        sog=[x for x in m["player_opportunities"]["EDM"] if x["market"]=="sog2"]
        self.assertEqual(sog[0]["l10_hits"],7)
        self.assertEqual(sog[0]["opponent_5v5_column"],"ca60")
        self.assertEqual(percent_rank(69,[40,69,90]),66.7)

    def test_stale_source_suppresses_opportunities(self):
        old=snapshot()
        old["teams"]["PHI"]["last_date"]="2026-10-30"
        feed=build(old,{"games":[game()]},"2026-11-15",self.now)
        self.assertEqual(feed["games"][0]["data_status"],"stale_or_incomplete")
        self.assertEqual(feed["games"][0]["player_opportunities"]["EDM"],[])

    def test_league_relative_tactical_signals(self):
        offense={"cf60":70,"xgf60":3.5,"ff60":56,"hdf60":14}
        defense={"ca60":72,"xga60":3.6,"fa60":55,"hda60":15}
        peer_values={"cf60":[40,50,60,70],"ca60":[40,50,60,72],
                     "xgf60":[1,2,3,3.5],"xga60":[1,2,3,3.6],
                     "ff60":[35,40,50,56],"fa60":[35,40,50,55],
                     "hdf60":[4,7,10,14],"hda60":[4,7,10,15]}
        signals=classify_for_shots(offense,defense,peer_values)
        self.assertEqual(len(signals),4)
        self.assertIn("shot-attempt pressure",signals[0])

    def test_relative_advantage_despite_no_pressure_trigger(self):
        van={"xg_share":0.4099,"xgf60":1.951,"xga60":2.809}
        vgk={"xg_share":0.5141,"xgf60":2.425,"xga60":2.291}
        form_van=[{"result":"L"} for _ in range(10)]
        form_vgk=[{"result":"W"} for _ in range(10)]
        assessment=assess_matchup(van,vgk,{"xg_share":0.3989},
                                  {"xg_share":0.4574},form_van,form_vgk,
                                  "VAN","VGK")
        self.assertEqual(assessment["lean"],"VGK")
        self.assertTrue(any("51.4%" in note for note in assessment["notes"]))
        self.assertTrue(any("below 50%" in note for note in assessment["notes"]))

    def test_interest_requires_agreeing_recent_and_longer_term_data(self):
        baseline={"status":"descriptive_only","lean":"VGK"}
        win5=[{"result":"W"} for _ in range(5)]
        loss5=[{"result":"L"} for _ in range(5)]
        strong=classify_interest(baseline,{"xg_share":.37},{"xg_share":.58},
                                 loss5+loss5,loss5+win5,{},"VAN","VGK")
        self.assertEqual(strong["level"],"strong")
        mixed=classify_interest(baseline,{"xg_share":.3989},{"xg_share":.4574},
                                loss5+loss5,loss5+win5,{},"VAN","VGK")
        self.assertEqual(mixed["level"],"mixed")
        self.assertTrue(any("L5" in x for x in mixed["reasons"]))
        empty=classify_interest({"status":"insufficient_data","lean":None},
                                 None,None,None,None,{},"VAN","VGK")
        self.assertEqual(empty["level"],"unavailable")

    def test_interest_is_not_a_betting_probability(self):
        signal=classify_interest({"status":"descriptive_only","lean":None},
                                 None,None,None,None,{"away_attacking_home":["x"],
                                                      "home_attacking_away":[]},"VAN","VGK")
        self.assertEqual(signal["level"],"watch")
        self.assertNotIn("probability",signal["label"].lower())

    def test_player_evidence_alignment_and_counter_signals(self):
        aligned=screen_player_evidence({"hits":9,"games":10},{"hits":5,"games":5},75,65,"sog2")
        self.assertEqual(aligned["tier"],"aligned")
        self.assertEqual(aligned["cautions"],[])
        caution=screen_player_evidence({"hits":9,"games":10},{"hits":2,"games":5},22,60,"sog2")
        self.assertEqual(caution["tier"],"mixed")
        self.assertGreaterEqual(len(caution["cautions"]),2)
        special=screen_player_evidence({"hits":9,"games":10},{"hits":5,"games":5},80,60,"points1")
        self.assertEqual(special["tier"],"aligned")
        self.assertTrue(any("special teams" in x for x in special["cautions"]))

    def test_balanced_market_shortlist_and_sort(self):
        players=[]
        for i in range(12):
            players.append({
              "player":f"Example {i:02d}","source_player_id":str(i),"latest_team":"EDM",
              "l5":{m:{"hits":4,"games":5} for m in ("sog2","blocks2","points1","assists1")},
              "l10":{m:{"hits":8,"games":10} for m in ("sog2","blocks2","points1","assists1")}})
        peers={key:[10,20,30] for key in ("cf60","ca60","xgf60","xga60")}
        listed=choose_players(players,"EDM","PHI",
                              {"cf60":30,"ca60":30,"xgf60":30,"xga60":30},
                              {"cf60":30,"ca60":30,"xgf60":30,"xga60":30},peers)
        self.assertEqual(len(listed),32)
        for market in ("sog2","blocks2","points1","assists1"):
            self.assertEqual(sum(x["market"]==market for x in listed),8)
        self.assertIn("screening",listed[0])

    def test_malformed_schedule_not_treated_as_empty(self):
        with self.assertRaisesRegex(ValueError,"games array"):
            parse_games({},"2026-11-15",self.now)
if __name__=="__main__":
    unittest.main()
