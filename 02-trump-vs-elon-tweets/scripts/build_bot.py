import pandas as pd,numpy as np,re,os,json
S=pd.Timestamp('2019-07-05'); L=[]
def demoji(s):
    if 'â\x80' in s or 'Ã' in s or 'Â' in s:
        try: return s.encode('cp1252',errors='ignore').decode('utf8',errors='ignore') if 'â€' in s else s.encode('latin1').decode('utf8')
        except Exception: return re.sub(r'â\x80[\x98\x99]',"'",re.sub(r'â\x80[\x9c\x9d]','"',re.sub(r'â\x80[\x93\x94]','-',s))).replace('Â',' ')
    return s
for n,a in (('Trump_Twitter','T'),('Trump_Truth_Social','T'),('Elon_to_Dec_2026','E')):
    d=pd.read_parquet(f'clean_{n}.parquet'); d=d[(d.t>=S)&~d.reply].copy(); d['txt']=d.clean.map(demoji).str.replace(r'\s+',' ',regex=True).str.replace('|','/').str.strip(); d=d[d.txt.str.findall(r"[A-Za-z0-9$#%']+").str.len()>=4]; d['a']=a; d['src']=n; L.append(d[['id','t','txt','a','src','crypto']])
d=pd.concat(L).sort_values('t'); d['m']=d.t.dt.floor('min'); d=d.drop_duplicates(['a','m']).drop_duplicates(['a','txt','m']).reset_index(drop=True)
r=np.random.default_rng(20261223); d=d.iloc[r.permutation(len(d))].reset_index(drop=True); d['n']=np.arange(10001,10001+len(d)); d['batch']=np.arange(len(d))//900; d['part']=(np.arange(len(d))%900)//300
d.to_parquet('bot/key.parquet')     # never shown to the readers
for (b,p),g in d.groupby(['batch','part']):
    open(f'bot/in/b{b:02d}_{p+1}.txt','w').write('\n'.join(f'{n}|{t[:300]}{"…" if len(t)>300 else ""}' for n,t in zip(g.n,g.txt))+'\n')
print(len(d),d.a.value_counts().to_dict(),'batches',d.batch.max()+1); print(max(os.path.getsize('bot/in/'+f) for f in os.listdir('bot/in')))
