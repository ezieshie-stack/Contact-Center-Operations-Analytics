"""
Schedule what-if: same agents, different shift pattern.

Compares the current weekday shift pattern with a recommended one and models the
service level each would give, hour by hour, using Erlang-C on the average
weekday call profile. Headcount and shift length do not change; only start
times and lunch hours move.

    python scripts/schedule_what_if.py   ->  data/schedule_what_if.csv
"""

from __future__ import annotations

import os

import pandas as pd

from erlang import agents_required, service_level

SHIFT_HOURS = 8
SHRINKAGE = 0.15
TARGET_S = 20.0

# Current pattern (as generated): share of agents per start hour, lunch 3-5h in.
CURRENT = {"starts": {7: 0.25, 8: 0.25, 9: 0.15, 11: 0.20, 13: 0.15}, "lunch_after": (3, 4, 5), "avoid": ()}
# Recommended: starts staggered every hour from 07:00 to 13:00 instead of bunched
# at 07:00-08:00, and lunches kept out of the 12:00 and 16:00 hours where possible.
# Found by searching start-time mixes (5% steps) for the one with no hour below
# the 80/20 target, then the highest call-weighted service level.
RECOMMENDED = {"starts": {7: 0.20, 8: 0.10, 9: 0.20, 10: 0.10, 11: 0.15, 12: 0.10, 13: 0.15},
               "lunch_after": (3, 4, 5), "avoid": (12, 16)}


def planned_by_hour(pattern: dict, agents: float) -> dict:
    """Expected agents on the phones per hour for a weekday with `agents` on shift."""
    out = {h: 0.0 for h in range(7, 21)}
    for start, share in pattern["starts"].items():
        options = [start + a for a in pattern["lunch_after"]]
        allowed = [h for h in options if h not in pattern["avoid"]] or options
        for h in range(start, min(start + SHIFT_HOURS, 21)):
            on = agents * share * (1 - SHRINKAGE)
            # spread lunches evenly over the allowed lunch hours
            if h in allowed:
                on *= 1 - 1 / len(allowed)
            out[h] += on
    return out


def main() -> None:
    hourly = pd.read_csv("data/staffing_by_hour.csv")
    sched = pd.read_csv("data/fact_schedule.csv")
    hist = hourly[hourly["segment"] == "history"].copy()
    hist["weekday"] = pd.to_datetime(hist["date"]).dt.day_of_week < 5
    calls = hist[hist["weekday"]].groupby("hour")["calls"].mean()
    aht = float(hist["aht_seconds"].iloc[0])

    sched["weekday"] = pd.to_datetime(sched["date_key"].astype(str)).dt.day_of_week < 5
    agents_per_weekday = sched[sched["weekday"]].groupby("date_key").size().mean()

    cur = planned_by_hour(CURRENT, agents_per_weekday)
    rec = planned_by_hour(RECOMMENDED, agents_per_weekday)

    rows = []
    for h, c in calls.items():
        rows.append({
            "hour": int(h),
            "avg_weekday_calls": round(float(c), 1),
            "agents_required": agents_required(float(c), aht),
            "agents_current": round(cur[h], 1),
            "agents_recommended": round(rec[h], 1),
            "sl_current": round(service_level(int(cur[h]), float(c), aht, TARGET_S), 3),
            "sl_recommended": round(service_level(int(rec[h]), float(c), aht, TARGET_S), 3),
        })
    out = pd.DataFrame(rows)
    w = out["avg_weekday_calls"] / out["avg_weekday_calls"].sum()
    summary = {
        "agents_per_weekday": round(float(agents_per_weekday), 1),
        "modeled_sl_current": round(float((out["sl_current"] * w).sum()), 3),
        "modeled_sl_recommended": round(float((out["sl_recommended"] * w).sum()), 3),
        "hours_below_target_current": int((out["sl_current"] < 0.8).sum()),
        "hours_below_target_recommended": int((out["sl_recommended"] < 0.8).sum()),
    }
    os.makedirs("data", exist_ok=True)
    out.to_csv("data/schedule_what_if.csv", index=False)
    print(out.to_string(index=False))
    print(summary)


if __name__ == "__main__":
    main()
