# Contact Center Operations Analytics: Why Service Fails at Noon and 4 PM

A contact center was missing its service target while scheduling about a fifth more agent-hours than it needed. I traced the
misses to when agents were scheduled, not how many, and modeled a new shift pattern that clears every weekday hour that
missed target, with the same staff.

![Power BI staffing page: agents needed vs scheduled by hour, and service level now vs recommended](docs/screenshots/staffing.png)

**Report:** [Power BI report (PDF)](powerbi/ContactCenter_report.pdf) · [Power BI file](powerbi/ContactCenter.pbix). The file opens in
Power BI Desktop (free) with the data already loaded. To refresh it, set the `DataFolder` parameter (Transform data,
Manage Parameters) to the folder holding the CSV files from [data/](data/).

**Findings memo for leadership:** [docs/FINDINGS.md](docs/FINDINGS.md)

| Service level | Abandonment | Where it fails | Cause | Fix |
|---|---|---|---|---|
| 74% vs 80% target | 10.9% | Noon and 4 to 8 pm on weekdays (recorded history) | Scheduled capacity does not match hourly demand | Re-stagger starts, same 34 agents a day |

## The problem

A 40-agent member-support center (intake, crisis, general support by phone, and chat) reported from manual phone-system
exports. Leadership did not trust the numbers: service level and abandonment were defined differently in different
reports, problems were spotted after they had already hurt service, and staffing was planned without a forward view.
The center answered 74% of contacts within 20 seconds against an 80% target, and about 1 in 9 callers hung up.

## What I did

1. **Agreed one definition for every KPI** and wrote them down ([data dictionary](docs/data_dictionary.md)), so the
   report and the checks use the same rules.
2. **Built the Power BI report:** a star-schema model, DAX measures, and four pages: an executive overview (KPIs and
   daily service level against the 80% target), a staffing page (agents needed vs scheduled by hour, current vs
   recommended schedule), an exceptions page (incident days and bad records) and a forecast page (contacts and
   agents needed for the next 3 weeks).
3. **Found where and why service fails** by breaking service level down by hour, day and queue, and comparing agents
   scheduled with agents needed each hour.
4. **Modeled a fix and wrote it up for leadership,** with a two-week pilot plan ([findings memo](docs/FINDINGS.md)).
5. **Made the numbers trustworthy:** reconciled every headline KPI and tested the data checks against planted problems.

## The result

| Finding | Evidence |
|---|---|
| Service fails at two predictable times | Weekdays: 53% at noon, 39 to 47% at 4 to 5 pm, then 73% at 6 pm and 60% at 7 pm, against 84 to 93% in the morning (recorded history) |
| Planned hours exceed the modeled requirement, but not in the right hours | 202 agent-hours planned per weekday against 169 needed |
| The gaps cost the most callers | Understaffed hours are a third of all hours but hold 58% of hang-ups |
| Two contributing factors | Lunches cluster at noon; half the agents leave at 3 to 4 pm while contacts stay high until 6 pm |
| A feasible fix exists in the staffing model | Starts staggered every hour from 7 am to 1 pm, lunches off the peaks: hours below target go from 3 to 0 |

![Power BI executive overview: KPI cards and daily service level against the 80% target](docs/screenshots/executive_overview.png)

The staffing page at the top shows the staffing model for an average weekday. The model and the recorded history
point at the same hours: the model puts noon at 60%, 4 pm at 35% and 5 pm at 48%, and the center recorded 53%, 39% and
47%. The history also records 6 pm and 7 pm below target (73% and 60%), where the model shows the average weekday
meeting it. The recommended schedule lifts every hour above 80% in the model; its tightest hour is 11 am at 82%.

**Exceptions page.** 25 queue-days had abandonment above their normal range. Four of them are real incidents, one in
each queue, where more than half of callers hung up (Intake 24 Feb 58.6%, Crisis 26 Mar 52.6%, General Support 15 Apr
66.2%, General Chat 5 May 55.2%); the other 21 are smaller flags for a quick review. The page also lists the 40 bad
records the checks caught (20 negative handle times, 20 missing).

![Power BI exceptions page: daily abandonment by queue, flagged days and bad records](docs/screenshots/exceptions.png)

**Forecast page.** Weekly contacts against the forecast, which predicts a slow rise of about 5 contacts a week; actual
weeks stay within about 2% of it. For the next 3 weeks the busiest hour needs 21 to 22 agents on weekdays and 11 at weekends.

![Power BI forecast page: weekly contacts vs forecast and agents needed for the next 3 weeks](docs/screenshots/forecast.png)

## Key decisions and why

**Service level counts abandoned calls against us.** Service level = answered within 20 seconds / all contacts offered.
Dividing by answered contacts only would read 83%, which looks like the 80% target is met, while hiding the 1 in 9
callers who gave up. The stricter definition shows 74%. Leadership needed numbers they could trust, so the honest one
won.

**Staffing is sized hour by hour, from measured handle time.** My first version sized staff from a daily total and an
assumed 5-minute call. It said 8 agents were needed at peak while 34 were scheduled and service was still poor, which
could not be right. Real calls averaged 7.3 minutes including after-call work, and daily totals hide the hourly peaks.
Rebuilding it per hour showed where the gaps really are. The model counts after-call work as part of handle time,
because an agent is not free for the next contact until it is done.

**Erlang-C for the staffing model.** It is the standard workforce-management formula for "how many agents do we need to
answer 80% of contacts in 20 seconds". It ignores callers who hang up, so it slightly overstates the agents needed,
which is the safe side for planning.

**The forecast is judged against a baseline.** "4% error" means nothing on its own, so the forecast is compared with a
simple "same day last week" forecast on 21 days it never saw. It is 27.7% more accurate.

**A pilot before a rollout.** Schedules affect people's lives, and the model is not reality. One team tries the new
pattern for two weeks; their noon and late-afternoon service is compared with the other teams before anyone else changes.

## How I know the numbers are right

- **Reconciled:** every headline KPI is calculated a second, independent way and matches the report.
- **Tested against known problems:** I planted 40 impossible records and 4 incident days in the data. The checks caught
  all 40 records and all 4 incidents.
- **Honest about false alarms:** the incident check flags more days than the 4 real ones. A 2-standard-deviation rule
  does that by design; a flag means "take a look", not "something broke". With real data I would tune the threshold
  with the team.
- **Bad data is flagged, not hidden:** impossible values are listed by the data checks and kept out of the
  handle-time measure rather than silently deleted.

### Model check: handle time

The first published staffing model sized agents from talk time only (385.0 seconds). The report's handle-time measure
is talk time plus after-call work (437.5 seconds), and an agent is not free until both are done, so the model was
corrected and rerun. Average weekday, same 34 agents:

| Figure | Talk time only (first version) | With after-call work (current) |
|---|---|---|
| Agent-hours needed, against 202 planned | 152 | 169 |
| Hours below 80%, current schedule | 2 (4 pm, 5 pm) | 3 (noon, 4 pm, 5 pm) |
| Modeled service at noon, current schedule | 84% | 60% (recorded history: 53%) |
| Hours below 80%, recommended schedule | 0 | 0 |
| Tightest hour, recommended schedule | 92% | 82% |
| Call-weighted service, current to recommended | 92% to 97% | 84% to 92% |
| Share of hang-ups in understaffed hours | 48% | 58% |

The recommendation held: planned hours still exceed the requirement, and the same re-staggered schedule still clears
every modeled hour with no extra agents. The margin is thinner than first estimated, and the corrected model now shows
the noon failure that the recorded history shows.

**The recommended schedule is feasible, not proven best.** It is one start-time mix that leaves no modeled hour below
target. The search that produced it is not part of this repository, so I do not claim it is the optimal mix.

## Limits, and what I would do with real data

- **The data is simulated.** 120 days, about 100,000 contacts, built to behave like a real center: busier weekdays, a
  midday peak, and waits that rise when fewer agents are on the phones. No real customer data is used.
- **The simulation contains the problem the analysis finds.** What this project shows is the method: define the KPIs,
  reconcile, break service down by hour, size staff, test a fix. On real data the same steps would find whatever the
  real problem is.
- **The staffing model is optimistic.** It uses an average day and assumes everyone works their full shift, so it shows
  84% service for the current schedule where the center achieved 74%. The improvement between the two schedules is the
  useful result, not the model's absolute number.
- **The simulated waits use talk time only.** The script that generates the history works out queueing from talk time
  without after-call work, while the staffing model uses the full handle time. The staffing model is therefore the
  stricter of the two.
- **Next steps with real data:** use the center's actual shrinkage (often 25 to 35%, not the 15% assumed here), look at
  weekends (64% service, the same dips), and test priority routing for the Crisis queue.

## Questions a reviewer might ask

**Is this client work?** No. It is an independent project on simulated data. My client work is the
[FIIT Co. project](https://github.com/ezieshie-stack/FIIT-Business-Analysis).

**Occupancy is only 43%. Isn't that low?** Yes, and it supports the finding: there is plenty of idle time overall, but
it sits in the morning while noon is swamped.

**Why not just hire more agents?** The center already plans more agent-hours than it needs. Hiring would add cost and
still leave the noon and late-afternoon gaps if the new people work the same shifts.

**Why does General Support lose the most callers?** It has the lowest service level (72.4%) and the highest abandonment
(12.6%) of the four queues; it is the first queue to watch in the pilot.

## My role

Independent project. I designed the analysis and the KPI rules, built the Power BI model and report, and wrote the
findings and recommendations.

## Technical detail

- **Power BI:** star schema (two fact tables, three lookup tables), DAX measures, Power BI Desktop. Report file
  `powerbi/ContactCenter.pbix`, PDF export `powerbi/ContactCenter_report.pdf` ([measures](docs/dax_measures.md)).
- **Python** (pandas, statsmodels): data generation, Holt-Winters forecast with a 21-day backtest, Erlang-C staffing,
  schedule what-if, control-chart anomaly checks and validation (`scripts/`).
- **Outputs:** `data/staffing_by_hour.csv` (required vs planned agents by hour), `data/schedule_what_if.csv` (current vs
  recommended pattern), [METRICS.md](METRICS.md) (validated numbers).
- **Run it:** `pip install -r requirements.txt`, then `python scripts/run_pipeline.py`.
