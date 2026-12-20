# Findings and Recommendations

**To:** Contact center leadership
**From:** David Ezieshi, Business Analyst
**Period reviewed:** January 25 to May 24, 2026 (120 days, about 100,000 contacts, 4 queues, 40 agents)
**Data:** simulated contact-center data built to behave like a real center (see the README)

## Summary

The center misses its service target, and the staffing analysis points to a mismatch between scheduled capacity and
hourly demand, not a shortage of people. On a typical weekday we plan about a fifth more agent-hours than the workload
needs, yet service falls apart at noon and from 4 pm into the evening. Agents are scheduled at the
wrong times: too many in the morning, too few when lunches overlap and when the early shifts go home. Moving shift start
times and lunch breaks, with the same people and the same 8-hour shifts, removes every weekday hour that misses target in
our staffing model.

## Where we stand

| Measure | Result | Target |
|---|---|---|
| Service level (answered within 20 seconds, of all contacts offered) | 74.0% | 80% |
| Abandonment (caller hung up before an answer) | 10.9% | |
| Average speed of answer | 56 seconds | |
| Average handle time (talk plus after-call work) | 7.3 minutes | |
| Schedule adherence | 91.8% | |

Weekdays run at 75.9% service level. Weekends are worse, at 63.8%, with 13.6% of callers hanging up.

## Findings

**1. Service breaks down at two predictable times of day.** On weekdays, service level is 84 to 93% through the morning,
then drops to 53% at noon and to 39% at 4 pm and 47% at 5 pm, and is still below target at 6 pm (73%) and 7 pm (60%). These are the same hours every week, so this is a planning
problem, not bad luck.

**2. We are not short of staff overall.** On an average weekday we plan 202 agent-hours on the phones against 169
needed (Erlang-C, 80% in 20 seconds, using our measured handle time). At 9 am we have about 19 agents on the phones where
10 would do. At noon and 4 pm we drop to, or below, what the workload needs.

**3. The understaffed hours hold most of our lost callers.** Hours where planned agents fall below the requirement are
about a third of all hours, but they account for 58% of abandoned contacts.

**4. Two contributing factors explain the gaps.**
- Lunches cluster around noon, at the busiest time of day.
- Half the agents start at 7 or 8 am and leave at 3 or 4 pm, while contacts stay high until about 6 pm.

**5. Agents are mostly where they should be.** Adherence is 91.8%. The issue is the schedule, not people missing shifts.

**6. General Support loses the most callers.** It has the lowest service level (72.4%) and the highest abandonment
(12.6%). Crisis does best (76.6%) but is still below target, which matters most for that queue.

## Recommendations

**1. Re-stagger shift starts (no new hires).** Move from starts bunched at 7 and 8 am to starts every hour from 7 am to
1 pm:

| Start time | 7:00 | 8:00 | 9:00 | 10:00 | 11:00 | 12:00 | 13:00 |
|---|---|---|---|---|---|---|---|
| Share of agents today | 25% | 25% | 15% | | 20% | | 15% |
| Recommended share | 20% | 10% | 20% | 10% | 15% | 10% | 15% |

**2. Keep lunches out of the noon and 4 pm hours** where the shift allows it.

**Expected effect (modeled).** In our Erlang-C model of an average weekday, the recommended pattern takes the hours below
target from 3 to 0 and the call-weighted service level from 84% to 92%, with the same 34 agents a day. The model
assumes an average day and full adherence, which is why its figures sit above the 74% we actually achieved. Read it as
the size of the improvement between the two schedules, not a promise of the final number.

**3. Pilot before rolling out.** Run the new pattern with one team for two weeks and compare service level at noon and
4 to 6 pm against the other teams.

**4. Look at weekends next.** Weekend service is 63.8% with the same noon and late-afternoon dips. The same method applies
once weekday changes are in place.

**5. Consider giving Crisis priority routing.** It is the queue where a long wait matters most and it is below target.

## How these numbers were produced

- KPIs follow one written definition each (see [data dictionary](data_dictionary.md)). The DAX measure logic,
  checked independently in Python, matches the validated report on every headline figure.
- Staffing requirements: Erlang-C per hour, 80% answered in 20 seconds, measured handle time including after-call work
  ([staffing_by_hour.csv](../data/staffing_by_hour.csv)).
- Schedule comparison: [schedule_what_if.csv](../data/schedule_what_if.csv), produced by `scripts/schedule_what_if.py`.
