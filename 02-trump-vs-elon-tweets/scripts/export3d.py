import json,numpy as np,pandas as pd
from ev import *
A=pd.read_parquet('posts.parquet'); CB,CD=Coin('BTC'),Coin('DOGE'); r1=json.load(open('res1_bd.json')); r2=json.load(open('res2.json')); O={}
def rd(x,k=6): return [None if v is None or not np.isfinite(v) else round(float(v),k) for v in x]
# average path after crypto posts
O['after_crypto']={f'{c}_{a}':dict(minute=[p[0] for p in r1['path'][f'{c}|{a}|crypto|{w}'] if p[0]>0],extra_pct=[round(p[1]*100,4) for p in r1['path'][f'{c}|{a}|crypto|{w}'] if p[0]>0]) for c,w in (('BTC','H2H'),('DOGE','FULL')) for a in 'TE'}
q=[z for z in r1['cells'] if z['win']=='H2H' and z['coin']=='BTC' and z['k'] in ('5','15','60','pre')]; O['btc_cells']=[dict(who=z['who'],posts=z['set'],minutes=z['k'],n=z['n'],extra_pct=round(z['extra']*100,5),normal_pct=round(z['normal']*100,4),lo=round(z['lo']*100,5),hi=round(z['hi']*100,5)) for z in q]
O['btc_diff']=[dict(posts=z['set'],minutes=z['k'],T_minus_E_pct=round(z['T_minus_E']*100,5),lo=round(z['lo']*100,5),hi=round(z['hi']*100,5)) for z in r1['diff'] if z['win']=='H2H' and z['coin']=='BTC' and z['k'] in ('5','15','60')]
O['doge_years']=[dict(year=int(y['y']),n=int(y['n']),extra_pct=round(y['extra']*100,3)) for y in r1['year'] if y['coin']=='DOGE' and y['who']=='E' and y['set']=='crypto' and y['k']==60]
# wrong dates: every shift from -180 to +180 days
d=A[(A.a=='E')&A.crypto&(A.t>=FULL[0])&(A.t<=FULL[1])]; real=np.nanmean(CD.ex(d.t,5)); fk=[float(np.nanmean(CD.ex(d.t,5,k*1440))) for k in list(range(-180,0))+list(range(1,181))]; O['wrong_dates']=dict(real_pct=round(real*100,3),fake_pct=[round(v*100,3) for v in fk],n_shifts=len(fk),max_fake=round(max(fk)*100,3))
# 23 doge posts
z=d[(d.t<'2022-01-01')&d.clean.str.contains(r'doge',case=False)]; x=CD.raw(z.t,5); k=np.isfinite(x); O['doge_posts_2019_21']=[dict(t=str(t)[:16],text=s[:120],move5_pct=round(v*100,2)) for t,s,v in zip(z.t[k],z.clean[k],x[k])]; print(len(x[k]),x[k].mean())
def path(C,t,a=-60,b=90):
    p=int(C.pos([t])[0]); base=C.o[p+1]; i=np.arange(a,b+1); v=C.o[np.clip(p+1+i,0,C.n-1)]/base-1; return dict(minute=i.tolist(),pct=[round(float(q)*100,3) for q in v])
def post(a,s): q=A[(A.a==a)&A.clean.str.startswith(s)]; return q.iloc[0]
P={}
for nm,a,s,C in (('one_word_doge','E','One word: Doge',CD),('literal_moon','E','SpaceX is going to put a literal',CD),('peoples_crypto','E','Dogecoin is the people',CD),('happy_meal','E','I will eat a happy meal',CD),('starship','E','Starship launch attempt now',CB),('phantom','T','Even "Phantom',CB),('tariff_pause','T','Based on the lack of respect that China',CB),('crypto_reserve','T','A U.S. Crypto Reserve will elevate',CB),('new_high_2019','T','New Stock Market high! I will never get bored',CB),('swine_flu','T','Sleepy Joe Biden was in charge of the H1N1',CB)):
    q=post(a,s); P[nm]=dict(who=a,time=q.t.strftime('%-d %b %Y %H:%M UTC'),text=q.clean,coin=C.name,**path(C,q.t))
q=A[(A.a=='T')&(A.clean=='AMERICA FIRST!')&(A.t>='2023-04-03')&(A.t<'2023-04-04')].iloc[0]; P['america_first']=dict(who='T',time=q.t.strftime('%-d %b %Y %H:%M UTC'),text=q.clean,coin='DOGE',**path(CD,q.t)); O['paths']=P
for k,v in P.items(): i=v['minute'].index(60); print(k,v['time'],v['coin'],v['pct'][i])
cu=r2['curve']; wk=cu['week']; O['race']=dict(week=wk,nofee_T=[round(v,2) for v in cu['T_gross']],nofee_E=[round(v,2) for v in cu['E_gross']],nofee_coin=[round(v,2) for v in cu['rand_med']],fee_T=[round(v,4) for v in cu['T_net']],fee_E=[round(v,4) for v in cu['E_net']])
print(cu['T_gross'][-1],cu['E_gross'][-1],cu['rand_med'][-1],cu['T_net'][-1],wk[0],wk[-1])
for z in O['btc_cells']+O['btc_diff']: print(z)
print(O['doge_years']); print(O['wrong_dates']['real_pct'],O['wrong_dates']['max_fake'],len(fk)); print(O['after_crypto'])
json.dump(O,open('results/film_data.json','w')); 
