"""Run every simulation the study needs and cache the outputs in data/sims.npz.

Plan family (model.crew_plan): x = (f1, f2, f3), the share of the repair crew at machine A on day 1, 2
and 3, each between 0.25 and 0.85. Output (model.wait_per_order): mean waiting time per order, in
minutes, over the three days. Each replication is seeded, and every plan in the same replication
gets the same random numbers (common random numbers).

What is simulated (seed ranges never overlap):
  candidates  2,000 random plans; 50 "full simulation" replications each (the plans a screen picks are
              looked up here) and 100 further "reference" replications, used only to score the picks
  training    for each of 20 repeats and each size n in 50, 100, 200, 300: a Latin hypercube of n plans,
              5 replications each; the seeds differ between repeats
  test        one Latin hypercube of 200 plans, with each repeat's 5 training seeds and with the
              100 reference seeds
Usage:  .venv/bin/python design.py <course code folder> [--workers 4]
"""
import argparse, csv, os, time
from multiprocessing import Pool
import numpy as np
from scipy.stats import qmc

LO, HI = 0.25, 0.85
N_CAND, N_TEST, SIZES, REPEATS = 2000, 200, (50, 100, 200, 300), 20
R_TRAIN, R_FULL, R_REF = 5, 50, 100
FULL_SEEDS = tuple(range(20_001, 20_001 + R_FULL))
REF_SEEDS = tuple(range(30_001, 30_001 + R_REF))


def train_seeds(rep):
    return tuple(range(10_001 + 100 * rep, 10_001 + 100 * rep + R_TRAIN))


def lhs(n, seed):
    return LO + (HI - LO) * qmc.LatinHypercube(d=3, seed=seed).random(n)


_code = None


def _init(course_dir):
    global _code
    from model import build
    _code = build(course_dir)


def _sim(job):
    from model import run, crew_plan, wait_per_order
    f, seeds = job
    out = [run(_code, crew_plan(f), s) for s in seeds]
    return [wait_per_order(r) for r in out], [r['wqA'] for r in out]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('course_dir'); ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    os.makedirs('data', exist_ok=True); os.makedirs('results', exist_ok=True)
    cand = LO + (HI - LO) * np.random.default_rng(12345).random((N_CAND, 3))
    test = lhs(N_TEST, 777)
    train = {(rep, n): lhs(n, 1000 * rep + n) for rep in range(REPEATS) for n in SIZES}
    current = np.array([[0.5, 0.5, 0.5]])

    blocks = [('cand_full', cand, FULL_SEEDS), ('cand_ref', cand, REF_SEEDS), ('test_ref', test, REF_SEEDS),
              ('current_ref', current, REF_SEEDS)]
    blocks += [(f'test_same_{rep}', test, train_seeds(rep)) for rep in range(REPEATS)]
    blocks += [(f'train_{rep}_{n}', X, train_seeds(rep)) for (rep, n), X in train.items()]
    total = sum(len(X) * len(s) for _, X, s in blocks)
    print(f'{total:,} simulation runs with {a.workers} workers', flush=True)

    out, done, t0 = {}, 0, time.time()
    with Pool(a.workers, initializer=_init, initargs=(a.course_dir,)) as pool:
        for name, X, seeds in blocks:
            res = pool.map(_sim, [(tuple(x), seeds) for x in X], chunksize=4)
            out[name] = np.array([r[0] for r in res], dtype=np.float32)
            out[name + '_wqA'] = np.array([r[1] for r in res], dtype=np.float32)
            done += len(X) * len(seeds)
            el = time.time() - t0
            print(f'  {name:14} {len(X):5} plans x {len(seeds):3} reps   {done:8,} runs  {el:6.0f} s  '
                  f'(about {el / done * (total - done):4.0f} s left)', flush=True)
    secs = time.time() - t0
    for (rep, n), X in train.items():
        out[f'X_train_{rep}_{n}'] = X
    np.savez_compressed('data/sims.npz', X_cand=cand, X_test=test, sizes=np.array(SIZES), repeats=REPEATS,
                        lo=LO, hi=HI, **out)

    full, ref = out['cand_full'].mean(1), out['cand_ref'].mean(1)
    with open('results/candidates.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['plan', 'f1', 'f2', 'f3', 'full_mean_50', 'reference_mean_100', 'reference_wqA_100'])
        for i in range(N_CAND):
            w.writerow([i, *np.round(cand[i], 4), round(float(full[i]), 4), round(float(ref[i]), 4),
                        round(float(out['cand_ref_wqA'][i].mean()), 4)])

    # how precisely the reference replications rank the candidates (paired, common random numbers)
    b = int(np.argmin(ref)); dif = out['cand_ref'] - out['cand_ref'][b]
    se = dif.std(1, ddof=1) / np.sqrt(R_REF); se[b] = np.inf
    near = int(np.sum((ref - ref[b]) < 2 * se))
    cur = out['current_ref'][0]
    lines = [f'# Simulations ({total:,} runs, {secs:.0f} s with {a.workers} workers, '
             f'{secs / total * 1000 * a.workers:.2f} ms per run per worker)', '',
             f'Plan family: share of the repair crew at machine A on days 1, 2, 3, each in [{LO}, {HI}]. '
             'Output: mean wait per order (min), 3 days.', '',
             f'- Current plan (0.5, 0.5, 0.5), {R_REF} reference replications: {cur.mean():.2f} min per order '
             f'(per-replication sd {cur.std(ddof=1):.2f}); wait at A {out["current_ref_wqA"][0].mean():.2f} min.',
             f'- Best of {N_CAND} candidates by the reference replications: plan {b}, '
             f'({cand[b, 0]:.3f}, {cand[b, 1]:.3f}, {cand[b, 2]:.3f}), {ref[b]:.2f} min per order; '
             f'wait at A {out["cand_ref_wqA"][b].mean():.2f} min.',
             f'- Same plan, current minus best, paired: {np.mean(cur - out["cand_ref"][b]):.2f} min per order.',
             f'- Worst candidate: {ref.max():.2f}; median candidate: {np.median(ref):.2f} min per order.',
             f'- Candidates within 2 paired standard errors of the best (the reference cannot tell them apart): {near}.',
             f'- Best candidate by the 50 full-simulation replications: plan {int(np.argmin(full))}; its reference '
             f'value is {ref[int(np.argmin(full))] - ref[b]:.3f} min per order above the best.']
    open('results/design_summary.md', 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
