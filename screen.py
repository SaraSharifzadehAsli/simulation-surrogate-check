"""Screening study: can an emulator pick a handful of plans for full simulation and still find a best plan?

For each repeat, training size and emulator: rank the 2,000 candidates by the emulator's prediction,
take the top k (k = 5, 10, 20), run the full simulation (50 replications, common random numbers) on
those k, and keep the one with the lowest full-simulation mean. Baselines: k candidates drawn at random;
and brute force, the full simulation of all 2,000 candidates.

The full simulation of every candidate was run once in design.py; here the k chosen plans are looked
up, and only k x 50 runs are charged. Picks are scored with the 100 reference replications, which
were not used for any choice:
  regret     reference mean of the picked plan minus that of the best candidate (min per order)
  near_best  the pick is within 2 paired standard errors of the best (the reference cannot tell them apart)
  best_in_k  the best candidate is among the k screened plans
  near_in_k  at least one near-best candidate is among the k screened plans
  same_as_brute  the pick is the plan that brute force (full simulation of all 2,000) picks
Usage:  .venv/bin/python screen.py      (reads data/sims.npz and data/predictions.npz;
                                         writes results/screening.csv, results/screen_summary.md)
"""
import csv
import numpy as np

KS = (5, 10, 20)
MODELS = ('linear', 'quadratic', 'gp', 'mlp', 'random')


def main():
    d, p = np.load('data/sims.npz'), np.load('data/predictions.npz')
    full, refr = d['cand_full'].mean(1), d['cand_ref']
    ref = refr.mean(1); best = int(np.argmin(ref)); N, R_full = len(ref), d['cand_full'].shape[1]
    r_train = d['train_0_50'].shape[1]
    se = (refr - refr[best]).std(1, ddof=1) / np.sqrt(refr.shape[1]); se[best] = np.inf
    near = (ref - ref[best]) < 2 * se                       # includes the best itself (se = inf)
    brute = N * R_full
    bp = int(np.argmin(full))                                # brute force: full simulation of every candidate
    rows = []
    for rep in range(int(d['repeats'])):
        rng = np.random.default_rng(500 + rep)
        for n in (int(x) for x in d['sizes']):
            for model in MODELS:
                for k in KS:
                    if model == 'random':
                        if n != int(d['sizes'][0]):
                            continue                         # random picks do not depend on n: keep one copy
                        top = rng.choice(N, k, replace=False); train_runs = 0
                    else:
                        top = np.argsort(p[f'{model}_{rep}_{n}'])[:k]; train_runs = n * r_train
                    pick = int(top[np.argmin(full[top])])
                    runs = train_runs + k * R_full
                    rows.append(dict(repeat=rep, n_train=n if model != 'random' else 0, model=model, k=k, pick=pick,
                                     regret=round(float(ref[pick] - ref[best]), 4), near_best=int(near[pick]),
                                     best_in_k=int(best in top), near_in_k=int(near[top].any()), same_as_brute=int(pick == bp),
                                     runs=runs, runs_saved=brute - runs))
    with open('results/screening.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

    def agg(model, n, k):
        r = [x for x in rows if x['model'] == model and x['n_train'] == n and x['k'] == k]
        g = np.array([x['regret'] for x in r])
        return (g.mean(), np.median(g), g.max(), np.mean([x['near_best'] for x in r]),
                np.mean([x['best_in_k'] for x in r]), np.mean([x['near_in_k'] for x in r]), r[0]['runs'], len(r),
                np.mean([x['same_as_brute'] for x in r]))

    head = ['| Screen | k | Runs used (saved vs brute force) | Regret mean | Regret median | Regret max | '
            'Pick near-best | Best plan in top k | A near-best plan in top k | Same pick as brute force |', '|---|---|---|---|---|---|---|---|---|---|']
    lines = [f'# Screening results ({N} candidates, {int(d["repeats"])} repeats, regret in minutes per order)', '',
             f'Best candidate by the reference replications: plan {best}, {ref[best]:.2f} min per order; '
             f'{int(near.sum())} candidates are within 2 paired standard errors of it ("near-best"). '
             f'Current plan for comparison: {d["current_ref"].mean():.2f}.',
             f'Brute force (full simulation of all {N} candidates, {brute:,} runs): picks plan {bp}, regret '
             f'{ref[bp] - ref[best]:.3f}, near-best: {"yes" if near[bp] else "no"}.',
             f'Median regret of a candidate drawn at random: {np.median(ref - ref[best]):.3f}.', '',
             '## 200 training plans (1,000 runs)', ''] + head
    for model in MODELS:
        for k in KS:
            n = 0 if model == 'random' else 200
            a = agg(model, n, k)
            lines.append(f'| {model} | {k} | {a[6]:,} ({brute - a[6]:,}) | {a[0]:.3f} | {a[1]:.3f} | {a[2]:.3f} | '
                         f'{a[3]:.0%} | {a[4]:.0%} | {a[5]:.0%} | {a[8]:.0%} |')
    lines += ['', '## Training size, k = 10 (mean regret; share of picks near-best)', '',
              '| Screen | ' + ' | '.join(f'{n} plans' for n in d['sizes']) + ' |', '|---|' + '---|' * len(d['sizes'])]
    for model in MODELS[:-1]:
        lines.append(f'| {model} | ' + ' | '.join(f'{agg(model, int(n), 10)[0]:.3f}; {agg(model, int(n), 10)[3]:.0%}'
                                                  for n in d['sizes']) + ' |')
    X = d['X_cand']; Xn = X[near]
    lines += ['', '## Where the near-best plans are, and where the misses went', '',
              f'Near-best candidates ({int(near.sum())}): share of the crew at A on day 1 from {Xn[:, 0].min():.2f} to '
              f'{Xn[:, 0].max():.2f} (mean {Xn[:, 0].mean():.2f}), day 2 {Xn[:, 1].min():.2f} to {Xn[:, 1].max():.2f} '
              f'(mean {Xn[:, 1].mean():.2f}), day 3 {Xn[:, 2].min():.2f} to {Xn[:, 2].max():.2f} (mean {Xn[:, 2].mean():.2f}).', '',
              'Picks that are not near-best, 200 training plans, k = 10: centre of the screen\'s top 10, the training plan '
              'with the lowest 5-replication mean, and the centre of the quadratic\'s top 10 in the same repeat.', '']
    for x in rows:
        if x['model'] in ('quadratic', 'gp', 'mlp') and x['n_train'] == 200 and x['k'] == 10 and not x['near_best']:
            rep = x['repeat']; c = lambda m: X[np.argsort(p[f'{m}_{rep}_200'])[:10]].mean(0)
            Xt, yt = d[f'X_train_{rep}_200'], d[f'train_{rep}_200'].mean(1)
            f3 = lambda v: '(' + ', '.join(f'{t:.2f}' for t in v) + ')'
            lines.append(f'- {x["model"]}, repeat {rep}, regret {x["regret"]:.3f}: top 10 centre {f3(c(x["model"]))}; '
                         f'best training plan {f3(Xt[np.argmin(yt)])}; quadratic top 10 centre {f3(c("quadratic"))}.')
    open('results/screen_summary.md', 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
