import json
import unittest
from src.audit import audit
from src.render_dashboard import render

def snapshot():
    teams={}
    sources={}
    window={"games":10,"first_date":"2026-10-28","last_date":"2026-11-14",
            "game_ids":[str(i) for i in range(10)],
            "xgf60":2.5,"xga60":2.0,"cf60":50.0,"ca60":40.0,
            "ff60":35.0,"fa60":30.0,"hdf60":8.0,"hda60":7.0,
            "xg_share":0.56,"corsi_share":0.5556,"fenwick_share":0.5385}
    from src.collect import TEAMS
    for code in TEAMS:
        teams[code]={"last_date":"2026-11-14","available_games":10,
                     "l5":dict(window,games=5,game_ids=[str(i) for i in range(5)]),
                     "l10":window.copy()}
        sources[code]={"status":"ok"}
    return {"schema_version":"mainer-collector-v1","season":"2026-27",
            "as_of":"2026-11-15","players":[
                {"player":"Example <script>","games_in_source":10,
                 "last_date":"2026-11-14","latest_team":"ANA",
                 "l5":{"sog2":{"games":5,"hits":3,"rate":.6,"mean":2.5}},
                 "l10":{"sog2":{"games":10,"hits":8,"rate":.8,"mean":3}}} for _ in range(101)],
            "teams":teams,
            "audit":{"skater_rows":200,"warnings":[],"generated_at_utc":"2026-11-15T19:00:00Z",
                     "team_5v5_sources":sources}}

class OfflineDashboardTests(unittest.TestCase):
    def test_audit_full_coverage(self):
        output=audit(snapshot())
        self.assertEqual(output["5v5_sources_ok"],32)
        self.assertEqual(output["complete_team_l10"],32)

    def test_html_embeds_json_and_escapes_markup(self):
        page=render(snapshot())
        self.assertIn('id="dataset"',page)
        self.assertIn("Mainer Special",page)
        embedded=page.split('id="dataset" type="application/json">')[-1].split('</script>')[0]
        self.assertNotIn("<script>",embedded)
        self.assertIn("u003cscript",page)

    def test_audit_rejects_invalid_metrics(self):
        snap=snapshot()
        snap["teams"]["ANA"]["l10"]["xgf60"]=-1
        with self.assertRaises(AssertionError):
            audit(snap)
if __name__=="__main__":
    unittest.main()
