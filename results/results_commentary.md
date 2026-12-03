## Validation

Before running the experiments, we compared the simulated server utilization with the theoretical offered load of each station, ρ = λ · E[S] / c.

| Station | Theoretical ρ | Adjusted ρ | Simulated utilization (95% CI) |
|---|---|---|---|
| Order takers (c = 3) | 0.489 | 0.458 | 0.458 ± 0.003 |
| Walk-in fulfillment (c = 2) | 1.000 | 0.937 | 0.933 ± 0.006 |
| Drive-thru fulfillment (c = 2) | 0.833 | 0.781 | 0.782 ± 0.010 |

The simulated values are lower than ρ. This is expected and is not a model error. Customers arrive only during the first 480 minutes, but the time averages are taken over [0, end_time]. That interval also includes the period after closing, when arrivals have stopped and the queues are emptying (mean end_time ≈ 512 min). The expected utilization is therefore ρ · 480 / end_time (*adjusted ρ*). The simulation matches this value within 0.003 at every station.

## Replication analysis (base scenario)

Each replication simulates one 480-minute working day that starts empty. The replications use independent seeds. We built 95% confidence intervals for the average delay in each queue. The target error margin is relative: β = 0.10 · x̄, which gives a half-width of at most 10% of the mean. A single absolute β would not suit these queues, because their delays differ by two orders of magnitude (≈0.2 min vs ≈17 min). The required number of replications is n ≈ (t · s / β)².

| Queue | Pilot mean ± hw (n₀ = 20) | Required n (from pilot) | Final mean ± hw (n = 201) | Relative error |
|---|---|---|---|---|
| Order | 0.182 ± 0.026 min | 40 | 0.161 ± 0.007 min | 0.041 |
| Walk-in fulfillment | 14.018 ± 3.065 min | 96 | 17.697 ± 1.583 min | 0.089 |
| Drive-thru fulfillment | 5.615 ± 0.941 min | 57 | 5.399 ± 0.491 min | 0.091 |

The 20 pilot runs underestimated the variance, especially for the walk-in queue, where ρ = 1. Running the 96 replications suggested by the pilot was therefore not enough. We used a sequential procedure: after each round, the required n was recomputed from the current mean and standard deviation, and new replications were added from the next unused seed. After 3 rounds and 201 replications, every queue met the 10% target in the base scenario. The factor experiments repeat the same procedure across all scenarios (see below).

## Factor experiments

We ran 9 scenarios, combining number of order takers {2, 3, 4} with drive-thru share {25%, 45% (base), 50%}. When the drive-thru share changes, the total arrival rate stays fixed at 0.733 customers/min.

**Number of replications.** The n = 201 found for the base scenario was not enough for every scenario: four delay estimates in three scenarios were slightly above the 10% target. We therefore applied the sequential procedure to all scenarios together. Starting from n₀ = 201, the required n was computed for every scenario × queue pair, the largest value was taken as the common n, and the missing replications were added to all scenarios. After 2 rounds, n = 226 for every scenario, and every relative error is at most 0.099.

**Common random numbers (CRN).** All scenarios use the same seeds, with separate random-number streams for walk-in arrivals, drive-thru arrivals, order times and fulfillment times. For scenarios with the same drive-thru share (only the number of order takers differs), the arrivals and service times are identical customer by customer, so the comparison isolates the effect of the order takers. When the drive-thru share changes, the arrival streams are rescaled, so the number and order of arrivals change and the service times are no longer assigned to the same customers. Across different drive-thru shares, CRN therefore gives only partial synchronisation.

| Scenario | Order delay | Walk-in delay | Drive-thru delay | Time in system (walk-in) | Time in system (drive-thru) |
|---|---|---|---|---|---|
| c=2, DT=25% | 1.17 ± 0.06 | 90.31 ± 2.93 | 0.60 ± 0.04 | 98.48 ± 2.96 | 8.78 ± 0.09 |
| c=2, DT=45% | 1.19 ± 0.05 | 17.08 ± 1.47 | 5.01 ± 0.46 | 25.26 ± 1.49 | 13.22 ± 0.49 |
| c=2, DT=50% | 1.18 ± 0.05 | 9.41 ± 0.93 | 8.90 ± 0.86 | 17.60 ± 0.95 | 17.08 ± 0.89 |
| c=3, DT=25% | 0.16 ± 0.01 | 91.17 ± 2.96 | 0.72 ± 0.05 | 98.33 ± 2.96 | 7.89 ± 0.06 |
| **c=3, DT=45% (base)** | **0.16 ± 0.01** | **17.69 ± 1.49** | **5.44 ± 0.48** | **24.85 ± 1.49** | **12.61 ± 0.49** |
| c=3, DT=50% | 0.16 ± 0.01 | 9.96 ± 0.95 | 9.46 ± 0.89 | 17.13 ± 0.95 | 16.62 ± 0.89 |
| c=4, DT=25% | 0.03 ± 0.00 | 91.28 ± 2.96 | 0.75 ± 0.05 | 98.31 ± 2.96 | 7.78 ± 0.06 |
| c=4, DT=45% | 0.03 ± 0.00 | 17.78 ± 1.49 | 5.50 ± 0.48 | 24.81 ± 1.49 | 12.54 ± 0.49 |
| c=4, DT=50% | 0.03 ± 0.00 | 10.03 ± 0.95 | 9.54 ± 0.89 | 17.08 ± 0.95 | 16.56 ± 0.89 |

*All values in minutes, mean ± 95% CI half-width, n = 226 replications per scenario.*

### Effect of the drive-thru share

The drive-thru share has by far the largest effect, because it decides how the fulfillment workload is split between the two counters.

- **25% drive-thru:** 75% of customers go to the walk-in counter, so its offered load is ρ = 0.733 · 0.75 · 5 / 2 ≈ 1.375. Demand is larger than capacity, so the walk-in queue grows all day. Walk-in delay rises to about 90 minutes and the walk-in counter is busy 99% of the time. The drive-thru counter is busy only 33% of the time, which means its workers are mostly idle. Because the walk-in backlog keeps the restaurant serving long after closing, the mean end_time grows to about 665 minutes (about 512 in the base case).
- **45% drive-thru (base):** The walk-in counter is still the bottleneck (ρ = 1.0, utilization 0.93), with about 18 minutes of delay compared with about 5 minutes at the drive-thru.
- **50% drive-thru:** Both counters have ρ ≈ 0.92. The two delays become almost equal (≈ 9–10 min) and the time in system for walk-in customers drops from about 25 to about 17 minutes.

So the system performs best when the workload is balanced between the two fulfillment counters, even though the total demand is the same.

### Effect of the number of order takers

The number of order takers has a strong effect on the order queue and a small effect on the rest of the system. With a drive-thru share of 45%, order delay falls from 1.19 min (2 takers) to 0.16 min (3 takers) and 0.03 min (4 takers). The order stage is not the bottleneck (utilization 0.46 with 3 takers), so the gain in total time is small: walk-in time in system goes from 25.26 to 24.85 and 24.81 min, and drive-thru time in system from 13.22 to 12.61 and 12.54 min (about 0.4–0.7 min).

Part of the time saved at the order stage is lost at fulfillment, where delays rise slightly as order takers are added (walk-in: 17.08 → 17.69 → 17.78 min; drive-thru: 5.01 → 5.44 → 5.50 min). With fewer order takers, the order stage acts like a filter that spaces out customers before fulfillment. With more takers, customers reach the fulfillment counters sooner and closer together. These differences are small in size but statistically significant. Because the scenarios with the same drive-thru share use identical customers (CRN), we compared them with a paired comparison: for each replication we took the difference between two scenarios and built a 95% confidence interval for the mean difference. None of the intervals contains 0 (DT = 45%, n = 226):

| Comparison | Walk-in fulfillment delay | Drive-thru fulfillment delay |
|---|---|---|
| c=3 − c=2 | +0.610 ± 0.076 min | +0.423 ± 0.050 min |
| c=4 − c=3 | +0.092 ± 0.014 min | +0.065 ± 0.010 min |
| c=4 − c=2 | +0.702 ± 0.081 min | +0.488 ± 0.054 min |

### Conclusion

The bottleneck of the restaurant is walk-in fulfillment, not order taking. An extra order taker cuts order delay sharply but shortens the customers' total time in the restaurant by less than a minute. Waiting times would improve much more by adding a walk-in fulfillment worker, or by shifting demand toward the drive-thru until the two counters are balanced.

### Notes and limitations

- In the 25% drive-thru scenarios the system is overloaded, so the results depend on the length of the working day. A longer day would produce even longer walk-in delays.
- CRN keeps customers fully synchronised only between scenarios with the same drive-thru share (see above).
- Drive-thru lane capacity and car blocking are not modelled.
