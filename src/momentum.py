"""Observed opportunity momentum: transparent L5 vs previous-five trends.

This is a descriptive change detector, not a probability model or a value bet.
Only include a metric when its two comparison windows have adequate observations.
"""
from __future__ import annotations
from statistics import mean

THRESHOLDS={"total_toi":1.5,"pp_toi":0.5,"shots":0.6}
LABELS={"rising":"Rising usage","declining":"Declining usage",
        "stable":"Stable opportunity","mixed":"Mixed signals",
        "unavailable":"Insufficient history"}

def shots_change(player:dict):
    games=player.get("recent_games") or []
    if len(games)<10:
        return None
    # All ten source appearances belong to the same provider window; no partial
    # trailing games, and no claim that shots represent a particular situation.
    recent=games[-5:]
    earlier=games[-10:-5]
    if any(not isinstance(g.get("shots"),int) or g["shots"]<0 for g in recent+earlier):
        return None
    return round(mean(g["shots"] for g in recent)-mean(g["shots"] for g in earlier),2)

def classify_momentum(player:dict,usage:dict|None):
    changes={
        "total_toi":(usage or {}).get("toi_recent_change_min"),
        "pp_toi":(usage or {}).get("pp_5v4_recent_change_min"),
        "shots":shots_change(player)
    }
    observed={key:round(value,2) for key,value in changes.items()
              if isinstance(value,(int,float)) and not isinstance(value,bool)}
    results={key:("up" if value>=THRESHOLDS[key] else
                  "down" if value<=-THRESHOLDS[key] else "flat")
             for key,value in observed.items()}
    up=sum(x=="up" for x in results.values())
    down=sum(x=="down" for x in results.values())
    if len(results)<2:
        level="unavailable"
    elif up>=2 and down==0:
        level="rising"
    elif down>=2 and up==0:
        level="declining"
    elif up and down:
        level="mixed"
    elif up==0 and down==0:
        level="stable"
    else:
        level="mixed"
    notes=[]
    metrics=(("total_toi","Total TOI","min/game"),
             ("pp_toi","5v4 PP TOI","min/game"),
             ("shots","Shots on goal","shots/game"))
    for key,name,unit in metrics:
        if key in observed:
            delta=observed[key]
            notes.append(f"{name}: {delta:+.2f} {unit} (recent five minus previous five)")
        else:
            notes.append(f"{name}: insufficient verified comparison history")
    return {"level":level,"label":LABELS[level],"changes":changes,
            "observed_metrics":len(results),
            "notes":notes,"method":"Direction thresholds: total TOI ±1.5 min, 5v4 PP TOI ±0.5 min, shots ±0.6/game. Rising/declining requires 2 agreeing indicators and none opposing. Differences are descriptive, not predictions.",
            "source_windows":"TOI: most recent five team games versus previous five team games, >=3 player appearances in each. Shots: player last five recorded games versus prior five."}
