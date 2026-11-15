import unittest
from src.team_assets import parse_last_ten, collect

def fixture(team="EDM",n=10):
    games=[]
    for i in range(n):
        away_wins=i%3==0
        period="OT" if i%3==1 else "REG"
        away_score=4 if away_wins else 2
        home_score=2 if away_wins else 3
        games.append({"id":2026020010+i,"gameType":2,"gameDate":f"2026-10-{i+1:02d}",
                      "gameState":"OFF","awayTeam":{"abbrev":"EDM","score":away_score},
                      "homeTeam":{"abbrev":"PHI","score":home_score},
                      "gameOutcome":{"lastPeriodType":period}})
    return {"games":games}
class TeamAssetTests(unittest.TestCase):
    def test_last_ten_distinguishes_regulation_loss_and_ot_loss(self):
        rows=parse_last_ten(fixture(),"EDM","2026-11-15")
        self.assertEqual(len(rows),10)
        self.assertEqual(rows[0]["result"],"W")
        self.assertEqual(rows[1]["result"],"OTL")
        self.assertEqual(rows[2]["result"],"L")

    def test_no_fabricated_ten_when_schedule_short(self):
        self.assertIsNone(parse_last_ten(fixture(n=9),"EDM","2026-11-15"))

    def test_slate_day_does_not_leak_into_pregame_form(self):
        payload=fixture()
        payload["games"].append({
          "id":2026020999,"gameType":2,"gameDate":"2026-11-15",
          "gameState":"OFF","awayTeam":{"abbrev":"EDM","score":5},
          "homeTeam":{"abbrev":"PHI","score":2},"gameOutcome":{"lastPeriodType":"REG"}})
        self.assertEqual(len(parse_last_ten(payload,"EDM","2026-11-15")),10)
        self.assertNotIn("2026020999",[g["game_id"] for g in parse_last_ten(payload,"EDM","2026-11-15")])

    def test_logo_asset_bundled_as_base64(self):
        svg=b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="2"/></svg>'
        def downloader(url):
            if url.endswith(".svg"):return svg
            return __import__("json").dumps(fixture()).encode()
        assets=collect(["EDM"],"2026","2026-11-15",download=downloader)
        self.assertEqual(len(assets["teams"]["EDM"]),10)
        self.assertTrue(assets["logo_assets"]["EDM"].startswith("data:image/svg+xml;base64,"))
        self.assertEqual(assets["audit"]["logos_ok"],["EDM"])
if __name__ == "__main__":
    unittest.main()
