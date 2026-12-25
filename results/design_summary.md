# Simulations (405,100 runs, 177 s with 4 workers, 1.75 ms per run per worker)

Plan family: share of the repair crew at machine A on days 1, 2, 3, each in [0.25, 0.85]. Output: mean wait per order (min), 3 days.

- Current plan (0.5, 0.5, 0.5), 100 reference replications: 24.02 min per order (per-replication sd 11.03); wait at A 87.35 min.
- Best of 2000 candidates by the reference replications: plan 1934, (0.657, 0.654, 0.514), 23.46 min per order; wait at A 80.85 min.
- Same plan, current minus best, paired: 0.56 min per order.
- Worst candidate: 30.01; median candidate: 24.91 min per order.
- Candidates within 2 paired standard errors of the best (the reference cannot tell them apart): 56.
- Best candidate by the 50 full-simulation replications: plan 1466; its reference value is 0.026 min per order above the best.
