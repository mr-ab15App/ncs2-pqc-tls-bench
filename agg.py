"""Aggregate the raw benchmark files in results/reps/r*/ and check them.

Writes:
  results/summary.csv   client-observed TLS time per (config, profile)
  results/bytes_cpu.csv handshake bytes (all reps, all profiles) and server CPU (P0)
  results/verify.txt    record counts, success, negotiated group and suite
"""
import csv, glob, os, re, sys, statistics as st, collections

N = {'P0': 1000, 'P1': 200, 'P2': 100, 'P3': 50}   # handshakes per run (reps.sh)
REPS = 5
SUITE = 'TLS_AES_256_GCM_SHA384'
GROUP = {'P-256': 'secp256r1', 'P-384': 'secp384r1'}  # OpenSSL names for classical groups
cfg = {}
for line in open('configs.txt'):
    label, certdir, groups = line.split()
    cfg[label] = GROUP.get(groups, groups)

lat = collections.defaultdict(lambda: collections.defaultdict(list))
byt = collections.defaultdict(lambda: {'s2c': [], 'c2s': []})
srv = collections.defaultdict(list)
problems, total, files = [], 0, 0
# every (configuration, profile, repetition) must have a client and a server file
for r in range(1, REPS + 1):
    for label in cfg:
        for p in N:
            for kind, ext in (('cli', 'csv'), ('srv', 'txt')):
                f = f'results/reps/r{r}/{kind}_{label}_{p}.{ext}'
                if not os.path.exists(f):
                    problems.append(f'missing {f}')
for f in sorted(glob.glob('results/reps/r*/cli_*.csv')):
    rep = f.split('/')[2]
    label, p = re.match(r'.*cli_(C\d_.*)_(P\d)\.csv', f).groups()
    rows = list(csv.DictReader(open(f)))
    files += 1; total += len(rows)
    if len(rows) != N[p]:
        problems.append(f'{f}: {len(rows)} rows, expected {N[p]}')
    for r in rows:
        if r['group'] != cfg[label]:
            problems.append(f"{f} row {r['i']}: group {r['group']}")
        if r['suite'] != SUITE:
            problems.append(f"{f} row {r['i']}: suite {r['suite']}")
    lat[(label, p)]['med'].append(st.median(float(r['tls_ms']) for r in rows))
    lat[(label, p)]['all'].extend(float(r['tls_ms']) for r in rows)
    lat[(label, p)]['n'].append(len(rows))
    byt[label]['s2c'].extend(int(r['s2c_bytes']) for r in rows)
    byt[label]['c2s'].extend(int(r['c2s_bytes']) for r in rows)
    s = open(f.replace('cli_', 'srv_').replace('.csv', '.txt')).read()
    m = re.search(r'SERVER ok=(\d+) cpu_ms_per_hs=([\d.]+)', s)
    if not m or int(m.group(1)) != N[p]:
        problems.append(f'{f}: server reports {m.group(1) if m else "nothing"} of {N[p]}')
    elif p == 'P0':
        srv[label].append(float(m.group(2)))

def pct(v, q):
    v = sorted(v); return v[int(round(q / 100 * (len(v) - 1)))]

with open('results/summary.csv', 'w', newline='') as fo:
    w = csv.writer(fo)
    w.writerow(['cfg', 'profile', 'reps', 'n_total', 'mean_of_medians_ms', 'min_median_ms', 'max_median_ms', 'pooled_p95_ms'])
    for (label, p) in sorted(lat):
        d = lat[(label, p)]
        w.writerow([label, p, len(d['med']), sum(d['n']), f"{st.mean(d['med']):.2f}", f"{min(d['med']):.2f}", f"{max(d['med']):.2f}", f"{pct(d['all'], 95):.2f}"])
with open('results/bytes_cpu.csv', 'w', newline='') as fo:
    w = csv.writer(fo)
    w.writerow(['cfg', 'handshakes', 's2c_min', 's2c_max', 'c2s_min', 'c2s_max', 'srv_cpu_reps', 'srv_cpu_mean_ms', 'srv_cpu_min_ms', 'srv_cpu_max_ms'])
    for label in sorted(byt):
        b, s = byt[label], srv[label]
        w.writerow([label, len(b['s2c']), min(b['s2c']), max(b['s2c']), min(b['c2s']), max(b['c2s']), len(s), f'{st.mean(s):.3f}', f'{min(s):.3f}', f'{max(s):.3f}'])
with open('results/verify.txt', 'w') as fo:
    exp = len(cfg) * REPS * sum(N.values())
    fo.write(f'client files: {files} (expected {len(cfg) * REPS * len(N)})\n')
    fo.write(f'handshakes recorded: {total} (expected {exp})\n')
    fo.write('the client exits on any failed handshake, so every recorded row is a completed handshake\n')
    fo.write(f'checked {len(cfg)} configurations x {len(N)} profiles x {REPS} repetitions for client and server files\n')
    fo.write(f'missing files, rows with wrong group or suite, or count mismatches: {len(problems)}\n')
    fo.writelines(x + '\n' for x in problems[:50])
print(open('results/verify.txt').read())
if problems or total != len(cfg) * REPS * sum(N.values()):
    sys.exit(1)
