"""Incomplete current NHL slate review must not invent analysis or be publishable."""
import unittest
from scripts.build_current_slate_review import build, fetch_assets
from src.render_matchups import render, eligible_coverage


def probe():
    return {"schema": "mainer-current-slate-source-probe-v1",
            "date_eastern": "2026-11-17",
            "publication_ready": False,
            "official_scoreboard": "https://api-web.nhle.com/v1/score/2026-11-17",
            "games": 1, "teams_expected": 2,
            "matchups": [{"id": "2026020301", "away": "ANA", "home": "BOS",
                          "start_utc": "2026-11-17T23:00:00+00:00", "game_state": "FUT"}],
            "teams": {"ANA": {"status": "incomplete", "blockers": ["verified_observed_pp_pk_missing"]},
                      "BOS": {"status": "source_complete_for_probe", "blockers": []}}}


class CurrentSlateMatchupsTests(unittest.TestCase):
    def test_build_all_matchups_without_fabrication(self):
        report = probe()
        data = build(report, generated_at="2026-11-17T17:00:00Z")
        self.assertTrue(data["review_only"])
        self.assertFalse(data["publication_ready"])
        self.assertEqual(data["games_upcoming"], 1)
        self.assertEqual(data["slate_shortlist"], [])
        row = data["games"][0]
        self.assertEqual(row["game"]["home"], "BOS")
        self.assertEqual(row["player_opportunities"], {"ANA": [], "BOS": []})
        self.assertEqual(row["data_status"], "incomplete")
        self.assertEqual(row["away_team"], {})
        self.assertEqual(row["review_interest"]["level"], "unavailable")
        self.assertIsNotNone(eligible_coverage(data, report))
        html = render(data, coverage_review=report)
        self.assertIn("UNPUBLISHED SOURCE-COVERAGE REVIEW", html)
        self.assertIn('"review_only":true', html)
        self.assertIn('"publication_ready":false', html)
        self.assertIn("Research source coverage", html)
        self.assertIn('id="section-slate"', html)
        self.assertIn('id="lineups"', html)

    def test_official_team_form_and_logos_populate_without_promoting_matchup_readiness(self):
        raw = probe()
        evidence = [{"game_id": str(2026020100 + k), "date": f"2026-11-{k+1:02d}",
                     "opponent": "NYR", "result": "W", "score": "4-2", "finish": "REG"}
                    for k in range(10)]
        calls = []
        def fake_collector(codes, season, cutoff):
            self.assertEqual(len(codes), 1)
            self.assertEqual(season, "2026")
            self.assertEqual(cutoff, "2026-11-17")
            code = codes[0]
            calls.append(code)
            return {"teams": {code: evidence}, "logo_assets": {
                code: "data:image/svg+xml;base64,PHN2Zz48L3N2Zz4="},
                "audit": {"form_ok": [code], "form_missing": {},
                          "logos_ok": [code], "logos_missing": {}}}
        assets = fetch_assets(raw, collect_one=fake_collector)
        self.assertCountEqual(calls, ["ANA", "BOS"])
        data = build(raw, assets=assets, generated_at="2026-11-17T17:00:00Z")
        game = data["games"][0]
        self.assertEqual(len(game["last10_form"]["away"]), 10)
        self.assertEqual(len(game["last10_form"]["home"]), 10)
        self.assertIn("base64,", game["team_logos"]["away"])
        self.assertIn("ANA", data["team_asset_audit"]["form_ok"])
        self.assertEqual(game["data_status"], "incomplete")
        self.assertEqual(game["player_opportunities"], {"ANA": [], "BOS": []})
        self.assertFalse(data["publication_ready"])
        html = render(data, coverage_review=raw)
        self.assertIn("data:image/svg+xml;base64,", html)
        self.assertIn("formtoken", html)

    def test_official_assets_fetch_fail_closed_by_team(self):
        raw = probe()
        def fake_collector(codes, season, cutoff):
            if codes == ["ANA"]:
                raise RuntimeError("simulated NHL API outage")
            return {"teams": {}, "logo_assets": {},
                    "audit": {"form_ok": [], "form_missing": {"BOS": "Unavailable"},
                              "logos_ok": [], "logos_missing": {"BOS": "Unavailable"}}}
        assets = fetch_assets(raw, collect_one=fake_collector)
        self.assertFalse(assets["teams"])
        self.assertIn("ANA", assets["audit"]["form_missing"])
        self.assertIn("BOS", assets["audit"]["logos_missing"])
        data = build(raw, assets=assets)
        self.assertFalse(data["games"][0]["last10_form"]["away"])
        self.assertIsNone(data["games"][0]["team_logos"]["away"])

    def test_january_uses_prior_nhl_season_start(self):
        raw = probe()
        raw["date_eastern"] = "2027-01-17"
        seasons = []
        def fake_collector(codes, season, cutoff):
            seasons.append(season)
            return {"teams": {}, "logo_assets": {},
                    "audit": {"form_ok": [], "form_missing": {},
                              "logos_ok": [], "logos_missing": {}}}
        fetch_assets(raw, collect_one=fake_collector)
        self.assertEqual(seasons, ["2026", "2026"])

    def test_different_game_or_team_fails_closed(self):
        for kind in ("game", "duplicate", "missing_team", "ready"):
            report = probe()
            if kind == "game":
                report["games"] = 2
            elif kind == "duplicate":
                report["matchups"][0]["home"] = "ANA"
            elif kind == "missing_team":
                del report["teams"]["BOS"]
            elif kind == "ready":
                report["publication_ready"] = True
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                build(report)

    def test_source_report_is_not_mutated(self):
        report = probe()
        old = dict(report)
        build(report)
        self.assertEqual(report, old)


if __name__ == "__main__":
    unittest.main()
