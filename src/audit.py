"""Validate published snapshot and produce a concise, human-readable audit."""
import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

REQUIRED=("xgf60","xga60","cf60","ca60","ff60","fa60","hdf60","hda60")

def audit(data):
    issues=[]
    assert data.get("schema_version") == "mainer-collector-v1", "Unsupported collector schema"
    assert len(data["players"]) >= 100, "Unusually few players"
    assert len(data["teams"]) == 32, "Expected all 32 NHL team slots"
    latest=[]
    complete5=[]
    complete10=[]
    for name,team in sorted(data["teams"].items()):
        last=team["last_date"]
        if last:
            assert last <= data["as_of"], f"{name}: game date after snapshot"
            latest.append((name,last))
        for n,group in ((5,complete5),(10,complete10)):
            w=team[f"l{n}"]
            if w is None:
                continue
            assert w["games"]==n, f"{name}: wrong window length"
            assert len(set(w["game_ids"]))==n, f"{name}: duplicate game ID in L{n}"
            assert w["last_date"]<=data["as_of"],f"{name}: future window"
            for key in REQUIRED:
                val=w.get(key)
                assert isinstance(val,(float,int)) and val>=0, f"{name}: missing {key} in L{n}"
            for key in ("xg_share","corsi_share","fenwick_share"):
                val=w.get(key)
                if val is not None:
                    assert 0<=val<=1,f"{name}: invalid {key}"
            group.append(name)
    for p in data["players"]:
        assert p["games_in_source"]>=1
        for n in (5,10):
            w=p[f"l{n}"]
            if w is not None:
                for metric,v in w.items():
                    assert v["games"]==n
                    assert 0<=v["hits"]<=n
                    assert 0<=v["rate"]<=1
    errors=Counter(v["status"] for v in data["audit"]["team_5v5_sources"].values())
    if errors.get("ok",0)<32:
        issues.append(f"MoneyPuck unavailable for {32-errors.get('ok',0)} team(s)")
    if len(complete10)<32:
        issues.append(f"Only {len(complete10)}/32 teams have complete L10 tactical windows")
    if not latest:
        raise AssertionError("No 5v5 dates")
    newest=max(d for _,d in latest)
    age=(date.fromisoformat(data["as_of"])-date.fromisoformat(newest)).days
    if age>3:issues.append(f"Newest 5v5 game is {age} days older than snapshot")
    return {"snapshot_as_of":data["as_of"],"latest_5v5_date":newest,
            "players":len(data["players"]),"skater_games":data["audit"]["skater_rows"],
            "5v5_sources_ok":errors.get("ok",0),"complete_team_l5":len(complete5),
            "complete_team_l10":len(complete10),"missing_team_l10":sorted(set(data["teams"])-set(complete10)),
            "warnings":issues}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",default="data/latest.json")
    p.add_argument("--report",default="data/audit.json")
    args=p.parse_args()
    result=audit(json.loads(Path(args.input).read_text(encoding="utf8")))
    Path(args.report).parent.mkdir(parents=True,exist_ok=True)
    Path(args.report).write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("Mainer data-quality report:")
    print(json.dumps(result,indent=2))
    if result["5v5_sources_ok"]<28 or result["complete_team_l5"]<28:
        raise SystemExit("FAIL: minimum 5v5 team-window threshold unmet")
if __name__=="__main__":
    main()
