"""Fit the emulators on each training design and test them on 200 held-out plans.

Emulators (inputs scaled to [0, 1]; each is trained on the 5-replication mean of each training plan):
  linear     least-squares plane in f1, f2, f3 (baseline)
  quadratic  least squares on f1, f2, f3, their squares and products (a classic response surface)
  gp         Gaussian process, scikit-learn: constant x RBF with one length scale per input, plus a
             white-noise term (nugget) for simulation noise; 5 optimizer restarts
  mlp        PyTorch network, 3 -> 64 -> 64 -> 1 (tanh), Adam, early stopping on 20% of the training
             plans; the prediction is the mean of 5 such networks with different starting weights
Test measures, per repeat and training size:
  rmse_same     RMSE against the test plans' 5-replication means with the training seeds (what the
                emulator saw: same random numbers)
  spearman_ref  rank correlation with the test plans' 100-replication reference means
  offset_ref    mean of (prediction - reference mean): the common level error shared by all plans
  cover90       share of test plans whose 5-replication mean lies in the GP's 90% predictive interval
                (the interval includes the nugget, so it is for a new 5-replication mean)
Usage:  .venv/bin/python emulate.py        (reads data/sims.npz; writes data/predictions.npz,
                                             results/emulators.csv, results/emulate_summary.md)
"""
import csv, time, warnings
import numpy as np, torch
from scipy.stats import spearmanr
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, RBF, WhiteKernel
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.exceptions import ConvergenceWarning

warnings.filterwarnings('ignore', category=ConvergenceWarning)
torch.set_num_threads(2)
MODELS = ('linear', 'quadratic', 'gp', 'mlp')
Z90 = 1.6449


def fit_mlp(X, y, seed):
    rng = np.random.default_rng(seed); perm = rng.permutation(len(X)); nv = max(5, len(X) // 5)
    va, tr = perm[:nv], perm[nv:]
    mu, sd = y[tr].mean(), y[tr].std()
    xt, yt = torch.tensor(X[tr], dtype=torch.float32), torch.tensor((y[tr] - mu) / sd, dtype=torch.float32)[:, None]
    xv, yv = torch.tensor(X[va], dtype=torch.float32), torch.tensor((y[va] - mu) / sd, dtype=torch.float32)[:, None]
    nets = []
    for j in range(5):
        torch.manual_seed(seed * 10 + j)
        m = torch.nn.Sequential(torch.nn.Linear(3, 64), torch.nn.Tanh(), torch.nn.Linear(64, 64), torch.nn.Tanh(), torch.nn.Linear(64, 1))
        opt = torch.optim.Adam(m.parameters(), lr=3e-3, weight_decay=1e-4)
        best, state, wait = 1e9, None, 0
        for ep in range(3000):
            opt.zero_grad(); loss = ((m(xt) - yt) ** 2).mean(); loss.backward(); opt.step()
            with torch.no_grad():
                v = ((m(xv) - yv) ** 2).mean().item()
            if v < best - 1e-5:
                best, state, wait = v, {k: t.clone() for k, t in m.state_dict().items()}, 0
            else:
                wait += 1
                if wait >= 200:
                    break
        m.load_state_dict(state); m.eval(); nets.append(m)

    def predict(Z):
        with torch.no_grad():
            z = torch.tensor(Z, dtype=torch.float32)
            return np.mean([n(z).numpy()[:, 0] for n in nets], 0) * sd + mu
    return predict


def fit(model, X, y, seed):
    if model == 'linear':
        m = LinearRegression().fit(X, y); return lambda Z: m.predict(Z), None
    if model == 'quadratic':
        P = PolynomialFeatures(2, include_bias=False); m = LinearRegression().fit(P.fit_transform(X), y)
        return lambda Z: m.predict(P.transform(Z)), None
    if model == 'gp':
        k = ConstantKernel(1.0, (1e-3, 1e3)) * RBF([0.5] * 3, (1e-2, 1e2)) + WhiteKernel(0.1, (1e-6, 1e1))
        m = GaussianProcessRegressor(k, normalize_y=True, n_restarts_optimizer=5, random_state=seed).fit(X, y)
        return (lambda Z: m.predict(Z)), m
    return fit_mlp(X, y, seed), None


def main():
    d = np.load('data/sims.npz'); lo, hi = float(d['lo']), float(d['hi'])
    sc = lambda X: (X - lo) / (hi - lo)
    Xc, Xt = sc(d['X_cand']), sc(d['X_test'])
    ref_t = d['test_ref'].mean(1)
    rows, preds, gp_info = [], {}, []
    for rep in range(int(d['repeats'])):
        same_t = d[f'test_same_{rep}'].mean(1)
        for n in d['sizes']:
            X, y = sc(d[f'X_train_{rep}_{n}']), d[f'train_{rep}_{n}'].mean(1).astype(float)
            for model in MODELS:
                t0 = time.time(); f, gp = fit(model, X, y, rep)
                pt, pc = f(Xt), f(Xc); secs = time.time() - t0
                preds[f'{model}_{rep}_{n}'] = pc.astype(np.float32)
                cover = ''
                if gp is not None:
                    _, sdt = gp.predict(Xt, return_std=True)        # includes the nugget: interval for a new 5-replication mean
                    cover = float(np.mean(np.abs(same_t - pt) <= Z90 * sdt))
                    kp = gp.kernel_.get_params()
                    gp_info.append((rep, int(n), kp['k1__k2__length_scale'], kp['k2__noise_level']))
                rows.append(dict(repeat=rep, n_train=int(n), model=model,
                                 rmse_same=float(np.sqrt(np.mean((pt - same_t) ** 2))),
                                 spearman_ref=float(spearmanr(pt, ref_t)[0]),
                                 offset_ref=float(np.mean(pt - ref_t)), cover90=cover, fit_seconds=round(secs, 2)))
            r = [x for x in rows if x['repeat'] == rep and x['n_train'] == n]
            print(f'repeat {rep} n {n:3}: ' + ', '.join(f"{x['model']} {x['rmse_same']:.3f}" for x in r), flush=True)
    np.savez_compressed('data/predictions.npz', **preds)
    with open('results/emulators.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

    sizes = [int(n) for n in d['sizes']]; reps = int(d['repeats'])
    lines = [f'# Emulator test results ({reps} repeats; 200 test plans; minutes per order)', '',
             'RMSE: against the test plans\' 5-replication means with the training seeds. Spearman: rank correlation '
             'with the 100-replication reference means. Mean over repeats [min, max].', '',
             '| Training plans (runs) | Emulator | RMSE | Spearman | GP 90% interval coverage |', '|---|---|---|---|---|']
    for n in sizes:
        for model in MODELS:
            r = [x for x in rows if x['n_train'] == n and x['model'] == model]
            e = np.array([x['rmse_same'] for x in r]); s = np.array([x['spearman_ref'] for x in r])
            c = np.array([x['cover90'] for x in r]) if model == 'gp' else None
            cov = f'{c.mean():.2f} [{c.min():.2f}, {c.max():.2f}]' if c is not None else ''
            lines.append(f'| {n} ({n * 5}) | {model} | {e.mean():.3f} [{e.min():.3f}, {e.max():.3f}] | '
                         f'{s.mean():.3f} [{s.min():.3f}, {s.max():.3f}] | {cov} |')
    off = np.array([x['offset_ref'] for x in rows if x['model'] == 'gp' and x['n_train'] == 200])
    sp = np.array([ref_t.std()])
    ls = np.array([g[2] for g in gp_info if g[1] == 200]); nz = np.array([g[3] for g in gp_info if g[1] == 200])
    ceil = np.array([spearmanr(d[f'test_same_{r}'].mean(1), ref_t)[0] for r in range(reps)])
    lines += ['', f'Ceiling: the test plans\' own 5-replication means (training seeds) have Spearman {ceil.mean():.3f} '
              f'[{ceil.min():.3f}, {ceil.max():.3f}] with the reference means. An emulator trained on 5 seeds learns the '
              'surface of those 5 seeds, so it cannot rank much better than this however many plans it sees.',
              f'Spread of the reference means over the 200 test plans (sd): {sp[0]:.3f} min per order.',
              f'Common level error of the GP at 200 plans, mean(prediction - reference) per repeat: '
              f'{off.min():+.2f} to {off.max():+.2f} min per order (it comes from the 5 training seeds and is shared by all plans).',
              f'GP at 200 plans, fitted length scales (inputs scaled to [0, 1]), median over repeats: '
              f'f1 {np.median(ls[:, 0]):.2f}, f2 {np.median(ls[:, 1]):.2f}, f3 {np.median(ls[:, 2]):.2f}; '
              f'nugget (normalized units) median {np.median(nz):.4f}.',
              f'Fit and predict time per emulator, mean over all fits: ' +
              ', '.join(f"{m} {np.mean([x['fit_seconds'] for x in rows if x['model'] == m]):.2f} s" for m in MODELS) + '.']
    open('results/emulate_summary.md', 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
