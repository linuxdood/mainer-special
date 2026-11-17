"""Offline source-layout and lineup provenance tests."""
import unittest

from src.observed_lineups import parse_game, parse_game_partial, collect, roster_map, observed_day, source_issue_type


def roster(prefix):
    def player(last,number):
        return {"firstName":{"default":"Sample"},
                "lastName":{"default":last},"sweaterNumber":number}
    return {
        "forwards":[player(f"{prefix}F{i}",i) for i in range(1,13)],
        "defensemen":[player(f"{prefix}D{i}",50+i) for i in range(1,7)],
        "goalies":[player(f"{prefix}GoalieA",90),player(f"{prefix}GoalieB",91)],
    }


def club_chunk(prefix, date_label):
    forward_rows=" ".join(
        f"L{i} "+ " ".join(f"{prefix}F{3*(i-1)+j} # {3*(i-1)+j}" for j in range(1,4))
        + " 10:00 together at 5-on-5"
        for i in range(1,5))
    defense_rows=" ".join(
        f"D{i} "+ " ".join(f"{prefix}D{2*(i-1)+j} # {50+2*(i-1)+j}" for j in range(1,3))
        + " 10:00 together at 5-on-5"
        for i in range(1,4))
    pp=(f"Power play PP 1 {prefix}F1 L {prefix}F2 C {prefix}F3 R {prefix}F4 R {prefix}D1 D 2:00 together on the power play "
        f"PP 2 {prefix}F5 L {prefix}F6 C {prefix}F7 R {prefix}F8 C {prefix}D2 D 0:50 together on the power play")
    pk=(f"Penalty kill PK 1 {prefix}F1 L {prefix}F2 C {prefix}D1 D {prefix}D2 D 1:00 together killing penalties "
        f"PK 2 {prefix}F3 L {prefix}F4 C {prefix}D3 D {prefix}D4 D 0:30 together killing penalties")
    return f"{prefix} {date_label} LW C RW {forward_rows} D D {defense_rows} {pp} {pk} "


def page():
    return "<html><body>Lines from last game "+club_chunk("MTL","Sat, Nov 14 vs COL")+club_chunk("NYR","Fri, Nov 13 at VAN")+" Behind the bench</body></html>"


class ObservedLineupsTests(unittest.TestCase):
    def setUp(self):
        self.rosters={"MTL":roster("MTL"),"NYR":roster("NYR")}
        self.game={"id":"2026020331","away":"MTL","home":"NYR"}

    def test_same_name_forward_and_defender_are_distinguished_by_jersey(self):
        r={
            "forwards":[{"firstName":{"default":"Elias"},"lastName":{"default":"Pettersson"},"sweaterNumber":40}],
            "defensemen":[{"firstName":{"default":"Elias"},"lastName":{"default":"Pettersson"},"sweaterNumber":25}],
        }
        jerseys,names,_=roster_map(r)
        self.assertEqual(jerseys["40"],"Elias Pettersson (#40)")
        self.assertEqual(jerseys["25"],"Elias Pettersson (#25)")
        self.assertNotEqual(names[("pettersson","F")][0],names[("pettersson","D")][0])

    def test_extract_verified_two_team_previous_game_rows(self):
        data=parse_game(page(),self.game,self.rosters,"2026-11-16")
        self.assertEqual(set(data),{"MTL","NYR"})
        self.assertEqual(len(data["MTL"]["forwards"]),4)
        self.assertEqual(len(data["MTL"]["defense"]),3)
        self.assertEqual([len(x) for x in data["MTL"]["special_teams"]],[5,5,4,4])
        self.assertEqual(data["MTL"]["special_teams_evidence"]["observed_date"],"2026-11-14")
        self.assertEqual(data["NYR"]["special_teams_evidence"]["observed_date"],"2026-11-13")

    def test_missing_player_jersey_does_not_invent_roster(self):
        corrupted=page().replace("MTLF1 # 1","MTLF1 # 999",1)
        with self.assertRaises(ValueError):
            parse_game(corrupted,self.game,self.rosters,"2026-11-16")

    def test_partial_team_failure_preserves_valid_opponent_only(self):
        damaged = page().replace("MTLF1 # 1", "MTLF1 # 999", 1)
        items, errors = parse_game_partial(damaged, self.game, self.rosters,
                                           "2026-11-16")
        self.assertNotIn("MTL", items)
        self.assertIn("MTL", errors)
        self.assertIn("NYR", items)
        feed = {"slate_date_eastern": "2026-11-16",
                "games": [{"game": self.game}]}
        collected, report = collect(feed, self.rosters, getter=lambda _: damaged)
        self.assertEqual(set(collected["teams"]), {"NYR"})
        self.assertEqual(report["missing_teams"], ["MTL"])
        self.assertEqual(report["verified_teams"], ["NYR"])
        self.assertIn("MTL", report["issues"])
        self.assertEqual(report["issue_types"]["MTL"], "official_roster_identity_unverified")

    def test_year_transition_and_stale_source_are_explicit(self):
        self.assertEqual(observed_day("Tue, Dec 30 at BOS", "2027-01-02"),
                         "2026-12-30")
        with self.assertRaisesRegex(ValueError, "too old"):
            observed_day("Thu, Nov 12 at BOS", "2026-12-30")
        with self.assertRaisesRegex(ValueError, "not prior"):
            observed_day("Thu, Nov 19 vs ANA", "2026-11-17")

    def test_source_issue_types_distinguish_absence_from_identity_mismatch(self):
        self.assertEqual(source_issue_type("ValueError: PP2: observation row missing"),
                         "special_team_unit_not_observed")
        self.assertEqual(source_issue_type("ValueError: PP1: unresolved surname/role Tkachuk/L"),
                         "official_last_game_player_identity_unresolved")
        self.assertEqual(source_issue_type("ValueError: Missing L4 5v5 source row"),
                         "missing_observed_5v5_line")
        self.assertEqual(source_issue_type("ValueError: PK1: expected 4 explicit player/position roles"),
                         "penalty_kill_skater_count_unverified")

    def test_repeat_team_can_never_be_readded_after_conflict(self):
        match = {"slate_date_eastern": "2026-11-16",
                 "games": [{"game": self.game} for _ in range(3)]}
        result, audit = collect(match, self.rosters, getter=lambda _: page())
        self.assertNotIn("MTL", result["teams"])
        self.assertNotIn("NYR", result["teams"])
        self.assertIn("MTL", audit["issues"])
        self.assertIn("NYR", audit["issues"])
        self.assertEqual(audit["team_count"], 0)

    def test_wrong_date_and_future_observation_rejected(self):
        with self.assertRaises(ValueError):
            parse_game(page(),self.game,self.rosters,"2026-11-13")

    def test_collect_does_not_claim_unresolved_matchups(self):
        slate={"slate_date_eastern":"2026-11-16","games":[{"game":self.game}]}
        source,audit=collect(slate,self.rosters,getter=lambda _: "<html>no lines</html>")
        self.assertEqual(source["teams"],{})
        self.assertEqual(audit["games_covered"],0)
        self.assertIn("MTL@NYR",audit["issues"])


if __name__=="__main__":
    unittest.main()
