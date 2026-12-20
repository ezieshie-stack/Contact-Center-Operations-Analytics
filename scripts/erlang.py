"""
Erlang-C staffing calculator.

Given a call volume, average handle time, and a service-level target, compute
the number of agents required. Used by the capacity-planning page.

Run standalone to produce data/staffing_by_hour.csv (agents required vs planned,
hour by hour) and data/staffing_requirements.csv (daily summary):

    python scripts/erlang.py
"""

from __future__ import annotations

import math
import os

import pandas as pd


def erlang_c(agents: int, traffic_intensity: float) -> float:
    """Probability that an arriving call has to wait (Erlang-C formula).

    agents              number of agents (servers), N
    traffic_intensity   offered load in Erlangs, A = lambda * AHT
    """
    if agents <= traffic_intensity:
        return 1.0  # system is overloaded, every call waits

    # sum_{k=0}^{N-1} A^k / k!
    summation = sum(traffic_intensity**k / math.factorial(k) for k in range(agents))
    last_term = traffic_intensity**agents / math.factorial(agents)
    erlang_b = last_term / (summation + last_term)
    rho = traffic_intensity / agents
    return erlang_b / (1 - rho * (1 - erlang_b))


def service_level(
    agents: int,
    calls: float,
    aht_seconds: float,
    target_seconds: float,
    period_seconds: float = 3600.0,
) -> float:
    """Fraction of calls answered within target_seconds for a given staffing."""
    arrival_rate = calls / period_seconds            # calls per second
    traffic = arrival_rate * aht_seconds             # Erlangs
    if agents <= traffic:
        return 0.0
    pw = erlang_c(agents, traffic)
    exponent = -(agents - traffic) * (target_seconds / aht_seconds)
    return 1 - pw * math.exp(exponent)


def agents_required(
    calls: float,
    aht_seconds: float,
    target_sl: float = 0.80,
    target_seconds: float = 20.0,
    period_seconds: float = 3600.0,
    max_agents: int = 500,
) -> int:
    """Smallest agent count that meets the service-level target."""
    if calls <= 0:
        return 0
    traffic = (calls / period_seconds) * aht_seconds
    n = max(1, math.floor(traffic))
    while n < max_agents:
        if service_level(n, calls, aht_seconds, target_seconds, period_seconds) >= target_sl:
            return n
        n += 1
    return max_agents


def occupancy(calls: float, aht_seconds: float, agents: int,
              period_seconds: float = 3600.0) -> float:
    if agents <= 0:
        return 0.0
    traffic = (calls / period_seconds) * aht_seconds
    return min(traffic / agents, 1.0)


SHIFT_HOURS = 8
SHRINKAGE = 0.15  # must match generate_data.py


def planned_agents_by_hour(schedule: pd.DataFrame) -> pd.DataFrame:
    """Agents planned on the phones per date and hour (on shift, not at lunch,
    after shrinkage). Adherence is left out: this is the plan, not what happened."""
    rows = []
    for r in schedule.itertuples(index=False):
        for h in range(r.shift_start_hour, r.shift_start_hour + SHIFT_HOURS):
            if h != r.lunch_hour:
                rows.append((r.date_key, h))
    p = pd.DataFrame(rows, columns=["date_key", "hour"]).value_counts().rename("on_shift").reset_index()
    p["agents_planned"] = (p["on_shift"] * (1 - SHRINKAGE)).round(1)
    p["date"] = pd.to_datetime(p["date_key"].astype(str)).dt.strftime("%Y-%m-%d")
    return p[["date", "hour", "agents_planned"]]


def build_from_forecast(
    forecast_csv: str = "data/forecast_daily.csv",
    interactions_csv: str = "data/fact_interactions.csv",
    schedule_csv: str = "data/fact_schedule.csv",
    out_csv: str = "data/staffing_requirements.csv",
    out_hourly_csv: str = "data/staffing_by_hour.csv",
    target_sl: float = 0.80,
    target_seconds: float = 20.0,
) -> pd.DataFrame:
    """Hour-by-hour staffing: agents required (Erlang-C) vs agents planned.

    - AHT is measured from answered contacts, not assumed.
    - History hours use the actual contacts offered in that hour.
    - Forecast hours spread the daily forecast with the average hourly profile
      for that weekday, and compare against the typical plan for that weekday-hour.
    Writes the hourly table plus a daily summary (peak-hour requirement).
    """
    fc = pd.read_csv(forecast_csv, parse_dates=["date"])
    f = pd.read_csv(interactions_csv, parse_dates=["interaction_datetime"])
    f = f[f["handle_seconds"].isna() | (f["handle_seconds"] >= 0)]
    # Handle time for staffing is talk time plus after-call work: an agent is not
    # free for the next contact until both are done. This matches the AHT measure
    # in the report (METRICS.md).
    ans = f[f["answered"] == 1]
    aht = float((ans["handle_seconds"] + ans["acw_seconds"]).mean())

    f["date"] = f["interaction_datetime"].dt.strftime("%Y-%m-%d")
    f["hour"] = f["interaction_datetime"].dt.hour
    actual = f.groupby(["date", "hour"]).size().rename("calls").reset_index()

    d = pd.to_datetime(actual["date"])
    actual["dow"] = d.dt.day_of_week
    daily_tot = actual.groupby("date")["calls"].transform("sum")
    actual["share"] = actual["calls"] / daily_tot
    profile = actual.groupby(["dow", "hour"])["share"].mean().reset_index()
    profile["share"] = profile["share"] / profile.groupby("dow")["share"].transform("sum")

    plan = planned_agents_by_hour(pd.read_csv(schedule_csv))
    pd_ = pd.to_datetime(plan["date"])
    plan["dow"] = pd_.dt.day_of_week
    typical = plan.groupby(["dow", "hour"])["agents_planned"].mean().round(1).reset_index()

    hist = actual[["date", "hour", "calls"]].assign(segment="history").merge(plan[["date", "hour", "agents_planned"]], on=["date", "hour"], how="left")
    future = fc[fc["segment"] == "forecast"].copy()
    future["dow"] = future["date"].dt.day_of_week
    future = future.merge(profile, on="dow")
    future["calls"] = future["forecast"].clip(lower=0) * future["share"]
    future["date"] = future["date"].dt.strftime("%Y-%m-%d")
    future = future.merge(typical, on=["dow", "hour"], how="left")
    future = future[["date", "hour", "calls", "agents_planned"]].assign(segment="forecast")

    hourly = pd.concat([hist, future], ignore_index=True)
    hourly["agents_planned"] = hourly["agents_planned"].fillna(0.0)
    hourly["aht_seconds"] = round(aht, 1)
    hourly["agents_required"] = [agents_required(c, aht, target_sl, target_seconds) for c in hourly["calls"]]
    hourly["staffing_gap"] = (hourly["agents_planned"] - hourly["agents_required"]).round(1)
    hourly["modeled_service_level"] = [
        round(service_level(int(a), c, aht, target_seconds), 3) if c > 0 else 1.0
        for a, c in zip(hourly["agents_planned"], hourly["calls"])
    ]
    hourly["calls"] = hourly["calls"].round(1)
    hourly = hourly[["date", "hour", "segment", "calls", "aht_seconds", "agents_required",
                     "agents_planned", "staffing_gap", "modeled_service_level"]].sort_values(["date", "hour"])
    os.makedirs(os.path.dirname(out_hourly_csv), exist_ok=True)
    hourly.to_csv(out_hourly_csv, index=False)

    peak = hourly.loc[hourly.groupby("date")["agents_required"].idxmax()]
    daily = hourly.groupby("date").agg(forecast_calls=("calls", "sum"), short_hours=("staffing_gap", lambda g: int((g < 0).sum()))).reset_index()
    daily = daily.merge(peak[["date", "calls", "agents_required"]].rename(columns={"calls": "busy_hour_calls"}), on="date")
    daily["aht_seconds"] = round(aht, 1)
    daily["modeled_occupancy"] = [round(occupancy(c, aht, n), 3) for c, n in zip(daily["busy_hour_calls"], daily["agents_required"])]
    daily["target_service_level"] = target_sl
    daily["forecast_calls"] = daily["forecast_calls"].round(1)
    daily["busy_hour_calls"] = daily["busy_hour_calls"].round(1)
    daily = daily[["date", "forecast_calls", "busy_hour_calls", "aht_seconds", "agents_required",
                   "modeled_occupancy", "target_service_level", "short_hours"]]
    daily.to_csv(out_csv, index=False)
    return daily


def main() -> None:
    # Quick sanity demo
    demo_calls, demo_aht = 100, 300
    n = agents_required(demo_calls, demo_aht)
    sl = service_level(n, demo_calls, demo_aht, 20.0)
    print(f"Demo: {demo_calls} calls/hr @ {demo_aht}s AHT -> "
          f"{n} agents, SL={sl:.1%}, occ={occupancy(demo_calls, demo_aht, n):.1%}")

    if os.path.exists("data/forecast_daily.csv"):
        out = build_from_forecast()
        print(f"Wrote hourly staffing (data/staffing_by_hour.csv) and a daily summary for "
              f"{len(out)} days -> data/staffing_requirements.csv")
        print(out.head().to_string(index=False))
    else:
        print("No data/forecast_daily.csv found; run scripts/forecast.py first.")


if __name__ == "__main__":
    main()
