# Can a cheap emulator screen repair plans? A workshop simulation with breakdowns

A simulation model is often used to choose among many plans, and each run costs time. This project
asks whether an emulator trained on a few hundred to a few thousand runs can pick a handful of plans
worth a full simulation, and how often that screen misses the best plan. The model is a small
discrete-event simulation of a workshop. The emulators are linear and quadratic regression, a
Gaussian process and a small neural network.

## Model

- **Workshop:** three machines. Type 1 orders arrive at machine A (every 70 minutes on average) and
  type 2 orders at machine B (every 15 minutes). Every order then goes to machine C. A and B break
  down at random and a repair team restores them. Each run covers three days from an empty shop.
- **Source:** a course project by Niusha Hejazi and Sara Sharifzadeh (Simulation, Sharif University
  of Technology, fall 2020). It is used here as corrected in a later check of that code: an
  interrupted service is no longer pushed back twice, and the busy-time counter restarts when a
  service starts at the end of a repair. Each source of randomness has its own random-number
  stream, so in a given replication every plan gets the same arrivals, services and breakdowns
  (common random numbers).
- **Course code is an input:** the course code is not in this repository. `model.py` reads it from
  a folder (the one that holds `Policy_Code_*.py`) and applies the changes above in memory. Its
  self-check reruns the course's current and proposed repair plans for replications 1 to 100 and
  gets the same mean wait at A as the earlier check of the code (84.22 and 80.32 minutes).

## Plans and output

- **Plan:** one repair crew is shared between machines A and B. A plan sets the share of the crew at
  A on day 1, day 2 and day 3 (f1, f2, f3, each from 0.25 to 0.85); the rest is at B. Repair speed is
  taken as proportional to the crew share, so the course model's repair times are divided by
  2 x share at A and by 2 x (1 - share) at B. The plan (0.5, 0.5, 0.5) gives exactly the course
  model's runs. The days follow the course's own repair rule (day 2 is minute 1,440 to 2,880).
- **Output:** mean wait per order, in minutes: the total waiting time of all orders in the queues at
  A, B and C (the sum of the course model's waiting-time counters) divided by the number of orders
  that arrived.
- **Changed from the first plan of this study:** the first plan was to use the wait at A, the
  bottleneck, as the output. But the wait at A depends only on how repairs at A are done. A plan
  family on repairs at A alone then has an obvious best plan: the fastest repairs. And in a trial
  run (not part of the scripts), plans that moved repair speed at A between parts of the three days,
  at the same average speed, changed the mean wait at A by at most about 1 minute out of about 95.
  Sharing one crew between A and B makes a real trade-off: more crew at A shortens the wait at A and
  lengthens it at B. The total wait of all orders weighs the two.

## Method

- **Candidates:** 2,000 random plans. Each gets 50 "full simulation" replications, used to choose
  among the plans a screen sends to full simulation, and 100 further "reference" replications, used
  only to score the final pick. All replications use common random numbers.
- **Training:** a Latin hypercube of n plans (n = 50, 100, 200 or 300), 5 replications each, so 250
  to 1,500 runs. The study is repeated 20 times with a new design and new seeds each time.
- **Test:** a separate Latin hypercube of 200 plans.
- **Emulators** (`emulate.py`): linear regression (baseline); quadratic regression (squares and
  products added); a Gaussian process in scikit-learn (constant times RBF kernel, one length scale
  per input, plus a white-noise nugget for simulation noise); a PyTorch network (3 inputs, two
  hidden layers of 64, mean of 5 networks, early stopping on 20% of the training plans).
- **Screen** (`screen.py`): rank the 2,000 candidates by the emulator, run the full simulation on the
  top k (k = 5, 10, 20) and keep the plan with the lowest full-simulation mean. Baselines: k plans
  drawn at random, and brute force (full simulation of all 2,000 candidates, 100,000 runs).
- **Scoring:** regret is the reference mean of the pick minus that of the best candidate. The
  reference cannot tell 56 candidates apart from the best (within 2 paired standard errors); a pick
  in that set is called near-best.
- **Counting runs:** to save time, `design.py` runs the full simulation of every candidate once and
  the screen looks up the k it picks. Only training runs plus k x 50 are charged to a screen.

## Results

Under the current plan the mean wait is 24.02 minutes per order. The best candidate, (0.657, 0.654,
0.514), gives 23.46: 0.56 minutes less (paired), and the wait at A falls from 87.35 to 80.85
minutes. The median candidate gives 24.91 and the worst 30.01. The near-best plans put 50% to 73% of
the crew at A on day 1 and 53% to 72% on day 2.

Emulators on the 200 test plans (`results/emulate_summary.md`; 20 repeats, mean [min, max]; RMSE in
minutes per order against the test plans' 5-replication means with the training seeds; Spearman
against the 100-replication reference means):

| Training plans (runs) | Emulator | RMSE | Spearman | GP 90% interval coverage |
|---|---|---|---|---|
| 50 (250) | gp | 0.355 [0.232, 0.458] | 0.839 [0.677, 0.932] | 0.85 [0.64, 0.94] |
| 200 (1000) | linear | 1.034 [0.750, 1.495] | 0.398 [-0.029, 0.506] |  |
| 200 (1000) | quadratic | 0.328 [0.251, 0.444] | 0.859 [0.724, 0.947] |  |
| 200 (1000) | gp | 0.213 [0.153, 0.272] | 0.847 [0.694, 0.950] | 0.89 [0.84, 0.94] |
| 200 (1000) | mlp | 0.222 [0.168, 0.266] | 0.847 [0.698, 0.946] |  |

Screening with 200 training plans (`results/screen_summary.md`; 20 repeats; regret in minutes per
order):

| Screen | k | Runs used (saved vs brute force) | Regret mean | Regret median | Regret max | Pick near-best | Best plan in top k | A near-best plan in top k | Same pick as brute force |
|---|---|---|---|---|---|---|---|---|---|
| linear | 10 | 1,500 (98,500) | 2.066 | 2.014 | 2.913 | 0% | 0% | 0% | 0% |
| quadratic | 5 | 1,250 (98,750) | 0.040 | 0.026 | 0.182 | 100% | 20% | 100% | 30% |
| quadratic | 10 | 1,500 (98,500) | 0.031 | 0.026 | 0.081 | 100% | 30% | 100% | 30% |
| gp | 5 | 1,250 (98,750) | 0.130 | 0.035 | 0.507 | 75% | 20% | 75% | 0% |
| gp | 10 | 1,500 (98,500) | 0.069 | 0.026 | 0.485 | 90% | 20% | 90% | 0% |
| gp | 20 | 2,000 (98,000) | 0.050 | 0.027 | 0.338 | 95% | 20% | 95% | 15% |
| mlp | 10 | 1,500 (98,500) | 0.082 | 0.031 | 0.485 | 85% | 25% | 90% | 0% |
| random | 10 | 500 (99,500) | 0.412 | 0.360 | 1.079 | 10% | 0% | 10% | 0% |

Brute force picks a plan with regret 0.026: with 50 replications it cannot find the best plan
either.

Effect of the number of training plans, k = 10 (mean regret; share of picks near-best):

| Screen | 50 plans | 100 plans | 200 plans | 300 plans |
|---|---|---|---|---|
| linear | 2.022; 0% | 2.089; 0% | 2.066; 0% | 2.059; 0% |
| quadratic | 0.036; 100% | 0.028; 100% | 0.031; 100% | 0.027; 100% |
| gp | 0.108; 90% | 0.056; 95% | 0.069; 90% | 0.101; 75% |
| mlp | 0.148; 70% | 0.157; 80% | 0.082; 85% | 0.073; 85% |

## What it means

- **A screen can replace most of the full simulation here.** With 1,000 training runs and a full
  simulation of 10 plans (1,500 runs, 1.5% of brute force), the quadratic, GP and network screens
  picked a near-best plan in 85% to 100% of repeats. Their mean regret was 0.03 to 0.08 minutes per
  order; brute force had 0.026.
- **The screen usually misses the single best candidate.** It was in the top 10 in 20% to 30% of
  repeats. But the reference cannot separate it from 55 other plans, so missing it costs little. The
  worst picks of the GP and the network cost about 0.5 minutes per order, close to the whole gain of
  the best plan over the current one (0.56).
- **The quadratic fit did best here.** The output is close to a bowl in the three shares, so
  the quadratic fit picked a near-best plan in all 20 repeats. The GP and the network had lower test
  RMSE but sometimes followed a dip that came from the 5 training seeds. In all 5 misses at k = 10,
  their top 10 sat next to the training plan that looked best under those seeds, while the
  quadratic's top 10 stayed near the centre of the near-best plans.
- **More training plans did not help.** From 50 to 300 plans, the rank correlation with the
  reference stayed between 0.80 and 0.86 for the quadratic, GP and network. The test plans' own
  5-replication means reach 0.849. With common random
  numbers, an emulator learns the surface of its 5 seeds. More replications per plan may be the
  better use of runs; this study did not test that.
- **Good for ranking, not for the level.** The GP's 90% intervals held 89% of the test values. But
  all its predictions share a level error of -4.3 to +8.9 minutes per order, set by the 5 training
  seeds, which is larger than the spread between plans (sd 1.15). The error does not change the
  ranking.
- **A straight line is not enough.** Linear regression cannot place a best plan inside the range.
  Its picks were worse than the median random plan (regret about 2 against 1.45).

## Limits

- A small model with assumed inputs, not fitted to data. The plan family is synthetic: repair speed
  proportional to crew share is an assumption. The results hold for this model and this family.
- Three inputs only. Real simulators often have many more, and a quadratic fit grows quickly with
  the number of inputs.
- Runs are cheap here (about 2 ms each). Runs are counted as the cost as if they were expensive.
- One candidate pool and one set of 50 full-simulation seeds serve all repeats; repeats differ in
  training design and seeds only. With 20 repeats, the differences between the quadratic, GP and
  network screens are a few misses each.
- The reference (100 replications) knows the best plan only up to a set of 56.
- No tuning of the emulators: one kernel for the GP, one size for the network.
- As in the course model, orders still waiting at the end of a run are left out of the waits.

## Run it

```
python3 -m venv .venv                      # Python 3.12 was used
.venv/bin/pip install -r requirements.txt
./run.sh <folder with the course code>     # about 7 minutes on an Apple M5 laptop with 4 workers
```

`run.sh` runs the model self-check, `design.py` (all simulations, about 4 minutes; set `WORKERS` to
change the number of processes), `emulate.py` (about 2.5 minutes), `screen.py` and `check.py`.
`check.py` recomputes the summary tables from the CSV files and checks that every table row in this
README appears in a summary.

Without the course code, the later steps run from the saved simulation outputs in `data/sims.npz`:

```
.venv/bin/python emulate.py && .venv/bin/python screen.py && .venv/bin/python check.py
```
