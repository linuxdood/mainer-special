import unittest
from src.shortlist import shortlist, MAX_PER_GAME, MAX_PER_MARKET

def player(name,market,tier="aligned",momentum="rising",hits=9):
    return {"player":name,"source_player_id":name,"team":"EDM","market":market,
            "l10_hits":hits,"l10_games":10,"l5_hits":4,"l5_games":5,
            "screening":{"tier":tier},
            "opportunity_momentum":{"level":momentum},
            "opponent_5v5_column":"ca60","opponent_league_percentile":71.9}

def game(i,people,status="ready"):
    return {"game":{"id":f"{i}","away":"EDM","home":"PHI"},
            "data_status":status,"player_opportunities":{"EDM":people,"PHI":[]}}

class ShortlistTests(unittest.TestCase):
    def test_balanced_across_games_and_markets(self):
        markets=["sog2","blocks2","points1","assists1"]
        games=[game(i,[player(f"P{i}_{n}",markets[n%4]) for n in range(5)]) for i in range(5)]
        result=shortlist(games)
        self.assertEqual(len(result),8)
        self.assertEqual({x["game_index"] for x in result},set(range(5)))
        self.assertTrue(all(sum(x["game_index"]==i for x in result)<=MAX_PER_GAME for i in range(5)))
        self.assertTrue(all(sum(x["market"]==m for x in result)<=MAX_PER_MARKET for m in markets))
        self.assertEqual(len({(x["team"],x["player"]) for x in result}),len(result))

    def test_historical_screening_and_stale_exclusion(self):
        unready=game(0,[player("Stale","sog2")],status="stale_or_incomplete")
        bad=player("Incomplete","sog2")
        bad["l10_games"]=8
        eligible=game(1,[bad,player("Verified","points1",tier="history")])
        output=shortlist([unready,eligible])
        self.assertEqual(len(output),1)
        self.assertEqual(output[0]["player"],"Verified")
        self.assertEqual(output[0]["game_index"],1)

    def test_evidence_tier_before_momentum(self):
        row=game(0,[player("MomentumOnly","points1","mixed","rising",10),
                    player("EvidenceFirst","assists1","aligned","stable",8)])
        result=shortlist([row])
        self.assertEqual(result[0]["player"],"EvidenceFirst")

    def test_never_fabricates_empty_slate(self):
        self.assertEqual(shortlist([]),[])
        self.assertEqual(shortlist([game(0,[])]),[])

    def test_no_duplicate_player_across_markets(self):
        p1=player("SameName","sog2")
        p2=player("SameName","points1")
        output=shortlist([game(0,[p1,p2])])
        self.assertEqual(len(output),1)

if __name__=="__main__":
    unittest.main()
