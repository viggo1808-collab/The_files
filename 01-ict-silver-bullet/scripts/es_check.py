import pickle, pandas as pd, numpy as np, sys, json
sys.path.insert(0, 'scripts'); from engine import run, stats
days = pickle.load(open('data/es_days_dev.pkl','rb')); idx = pd.Index([d['sess'] for d in days])
R = lambda s: {k:(round(float(v),3) if isinstance(v,(float,np.floating)) else v) for k,v in s.items()}
res = {}
c = run(days); b = run(days, W=600, tf=5, entry='ce', target='2R', need_sweep=False)
res['es_canonical'] = R(stats(c, idx, 'ES')); res['mes_canonical'] = R(stats(c, idx, 'MES'))
res['es_best'] = R(stats(b, idx, 'ES')); res['mes_best'] = R(stats(b, idx, 'MES'))
res['es_canonical_grossR'] = float((c.pts/c.risk).mean()); res['es_best_grossR'] = float((b.pts/b.risk).mean())
print(json.dumps(res, indent=1)); json.dump(res, open('out_es.json','w'), indent=1)
