# Screening results (2000 candidates, 20 repeats, regret in minutes per order)

Best candidate by the reference replications: plan 1934, 23.46 min per order; 56 candidates are within 2 paired standard errors of it ("near-best"). Current plan for comparison: 24.02.
Brute force (full simulation of all 2000 candidates, 100,000 runs): picks plan 1466, regret 0.026, near-best: yes.
Median regret of a candidate drawn at random: 1.450.

## 200 training plans (1,000 runs)

| Screen | k | Runs used (saved vs brute force) | Regret mean | Regret median | Regret max | Pick near-best | Best plan in top k | A near-best plan in top k | Same pick as brute force |
|---|---|---|---|---|---|---|---|---|---|
| linear | 5 | 1,250 (98,750) | 2.453 | 2.368 | 3.431 | 0% | 0% | 0% | 0% |
| linear | 10 | 1,500 (98,500) | 2.066 | 2.014 | 2.913 | 0% | 0% | 0% | 0% |
| linear | 20 | 2,000 (98,000) | 1.694 | 1.663 | 2.516 | 0% | 0% | 0% | 0% |
| quadratic | 5 | 1,250 (98,750) | 0.040 | 0.026 | 0.182 | 100% | 20% | 100% | 30% |
| quadratic | 10 | 1,500 (98,500) | 0.031 | 0.026 | 0.081 | 100% | 30% | 100% | 30% |
| quadratic | 20 | 2,000 (98,000) | 0.032 | 0.026 | 0.150 | 100% | 35% | 100% | 40% |
| gp | 5 | 1,250 (98,750) | 0.130 | 0.035 | 0.507 | 75% | 20% | 75% | 0% |
| gp | 10 | 1,500 (98,500) | 0.069 | 0.026 | 0.485 | 90% | 20% | 90% | 0% |
| gp | 20 | 2,000 (98,000) | 0.050 | 0.027 | 0.338 | 95% | 20% | 95% | 15% |
| mlp | 5 | 1,250 (98,750) | 0.121 | 0.031 | 0.541 | 80% | 25% | 80% | 0% |
| mlp | 10 | 1,500 (98,500) | 0.082 | 0.031 | 0.485 | 85% | 25% | 90% | 0% |
| mlp | 20 | 2,000 (98,000) | 0.065 | 0.027 | 0.374 | 90% | 35% | 90% | 20% |
| random | 5 | 250 (99,750) | 0.642 | 0.538 | 1.828 | 10% | 0% | 10% | 0% |
| random | 10 | 500 (99,500) | 0.412 | 0.360 | 1.079 | 10% | 0% | 10% | 0% |
| random | 20 | 1,000 (99,000) | 0.308 | 0.225 | 0.686 | 30% | 0% | 30% | 0% |

## Training size, k = 10 (mean regret; share of picks near-best)

| Screen | 50 plans | 100 plans | 200 plans | 300 plans |
|---|---|---|---|---|
| linear | 2.022; 0% | 2.089; 0% | 2.066; 0% | 2.059; 0% |
| quadratic | 0.036; 100% | 0.028; 100% | 0.031; 100% | 0.027; 100% |
| gp | 0.108; 90% | 0.056; 95% | 0.069; 90% | 0.101; 75% |
| mlp | 0.148; 70% | 0.157; 80% | 0.082; 85% | 0.073; 85% |

## Where the near-best plans are, and where the misses went

Near-best candidates (56): share of the crew at A on day 1 from 0.50 to 0.73 (mean 0.60), day 2 0.53 to 0.72 (mean 0.63), day 3 0.45 to 0.68 (mean 0.58).

Picks that are not near-best, 200 training plans, k = 10: centre of the screen's top 10, the training plan with the lowest 5-replication mean, and the centre of the quadratic's top 10 in the same repeat.

- mlp, repeat 6, regret 0.460: top 10 centre (0.80, 0.67, 0.55); best training plan (0.78, 0.69, 0.54); quadratic top 10 centre (0.67, 0.64, 0.51).
- gp, repeat 9, regret 0.354: top 10 centre (0.77, 0.68, 0.57); best training plan (0.79, 0.72, 0.62); quadratic top 10 centre (0.67, 0.64, 0.52).
- mlp, repeat 11, regret 0.127: top 10 centre (0.68, 0.70, 0.65); best training plan (0.66, 0.70, 0.66); quadratic top 10 centre (0.66, 0.68, 0.58).
- gp, repeat 14, regret 0.485: top 10 centre (0.43, 0.68, 0.61); best training plan (0.36, 0.73, 0.61); quadratic top 10 centre (0.50, 0.64, 0.51).
- mlp, repeat 14, regret 0.485: top 10 centre (0.42, 0.68, 0.56); best training plan (0.36, 0.73, 0.61); quadratic top 10 centre (0.50, 0.64, 0.51).
