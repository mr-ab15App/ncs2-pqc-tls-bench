import csv,glob,re,statistics as st,collections
d=collections.defaultdict(lambda: collections.defaultdict(list))
for f in glob.glob('results/reps/r*/cli_*.csv'):
    rep=f.split('/')[1]; m=re.match(r'.*cli_(C\d)_(.*)_(P\d)\.csv',f); c,n,p=m.groups()
    r=list(csv.DictReader(open(f)))
    t=[float(x['tls_ms']) for x in r]
    d[(c,n)][p+'_med'].append(st.median(t))
    d[(c,n)][p+'_all'].extend(t)
    d[(c,n)][p+'_n'].append(len(r))
    if p=='P0':
        s=open(f.replace('cli_','srv_').replace('.csv','.txt')).read().split('cpu_ms_per_hs=')[1].split()[0]
        d[(c,n)]['srv'].append(float(s)); d[(c,n)]['s2c']=sorted({x['s2c_bytes'] for x in r}); d[(c,n)]['c2s']=sorted({x['c2s_bytes'] for x in r})
def pct(v,q): v=sorted(v); return v[int(round(q/100*(len(v)-1)))]
print("cfg,profile,reps,n_total,mean_of_medians,min_median,max_median,pooled_p95")
for k in sorted(d):
    for p in ['P0','P1','P2','P3']:
        md=d[k][p+'_med']; print(f"{k[0]}_{k[1]},{p},{len(md)},{sum(d[k][p+'_n'])},{st.mean(md):.2f},{min(md):.2f},{max(md):.2f},{pct(d[k][p+'_all'],95):.2f}")
    s=d[k]['srv']; print(f"{k[0]}_{k[1]},srvcpu,{len(s)},,{st.mean(s):.3f},{min(s):.3f},{max(s):.3f},bytes s2c {d[k]['s2c']} c2s {d[k]['c2s']}")
