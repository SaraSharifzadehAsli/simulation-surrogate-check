"""Check that the numbers in the summaries match the CSV files, and that README tables quote the summaries.

Recomputes every table row of results/emulate_summary.md from results/emulators.csv, every row of
results/screen_summary.md from results/screening.csv, and the best, worst and median candidate in
results/design_summary.md from results/candidates.csv (plain csv module, no shared code with the
scripts that wrote them). Then checks that each table row in README.md appears in a summary.
Usage:  .venv/bin/python check.py
"""
import csv, statistics as st

def rows(path):
    return list(csv.DictReader(open(path)))

def pct(x):
    return f'{x:.0%}'

errors, checked = [], 0

def expect(line, text, where):
    global checked
    checked += 1
    if line not in text:
        errors.append(f'{where}: not found: {line}')

emu, emu_md = rows('results/emulators.csv'), open('results/emulate_summary.md').read()
for n in sorted({int(r['n_train']) for r in emu}):
    for m in ('linear', 'quadratic', 'gp', 'mlp'):
        r = [x for x in emu if int(x['n_train']) == n and x['model'] == m]
        e = [float(x['rmse_same']) for x in r]; s = [float(x['spearman_ref']) for x in r]
        cov = ''
        if m == 'gp':
            c = [float(x['cover90']) for x in r]; cov = f'{st.mean(c):.2f} [{min(c):.2f}, {max(c):.2f}]'
        expect(f'| {n} ({n * 5}) | {m} | {st.mean(e):.3f} [{min(e):.3f}, {max(e):.3f}] | '
               f'{st.mean(s):.3f} [{min(s):.3f}, {max(s):.3f}] | {cov} |', emu_md, 'emulate_summary.md')

scr, scr_md = rows('results/screening.csv'), open('results/screen_summary.md').read()
def agg(m, n, k):
    r = [x for x in scr if x['model'] == m and int(x['n_train']) == n and int(x['k']) == k]
    g = [float(x['regret']) for x in r]
    f = lambda c: st.mean(int(x[c]) for x in r)
    return g, f, int(r[0]['runs']), int(r[0]['runs_saved'])
for m in ('linear', 'quadratic', 'gp', 'mlp', 'random'):
    for k in (5, 10, 20):
        g, f, runs, saved = agg(m, 0 if m == 'random' else 200, k)
        expect(f'| {m} | {k} | {runs:,} ({saved:,}) | {st.mean(g):.3f} | {st.median(g):.3f} | {max(g):.3f} | '
               f'{pct(f("near_best"))} | {pct(f("best_in_k"))} | {pct(f("near_in_k"))} | {pct(f("same_as_brute"))} |',
               scr_md, 'screen_summary.md')
sizes = sorted({int(x['n_train']) for x in scr} - {0})
for m in ('linear', 'quadratic', 'gp', 'mlp'):
    cells = []
    for n in sizes:
        g, f, _, _ = agg(m, n, 10); cells.append(f'{st.mean(g):.3f}; {pct(f("near_best"))}')
    expect(f'| {m} | ' + ' | '.join(cells) + ' |', scr_md, 'screen_summary.md')

cand, des_md = rows('results/candidates.csv'), open('results/design_summary.md').read()
ref = [float(x['reference_mean_100']) for x in cand]
b = min(range(len(ref)), key=ref.__getitem__)
expect(f'plan {b}, ', des_md, 'design_summary.md')
expect(f'{ref[b]:.2f} min per order', des_md, 'design_summary.md')
expect(f'Worst candidate: {max(ref):.2f}; median candidate: {st.median(ref):.2f}', des_md, 'design_summary.md')

summaries = emu_md + scr_md + des_md
for line in open('README.md').read().splitlines():
    if line.startswith('| ') and not line.startswith('|---') and any(ch.isdigit() for ch in line):
        expect(line, summaries, 'README.md')

print(f'{checked} checks, {len(errors)} errors')
for e in errors:
    print(' ', e)
raise SystemExit(1 if errors else 0)
