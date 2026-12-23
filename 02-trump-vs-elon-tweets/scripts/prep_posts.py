"""Final post tables. Truth Social from the official feed; CNN copy only fills posts the feed lacks. Own posts, one event per man and minute."""
import warnings; warnings.filterwarnings('ignore')
import pandas as pd,re,glob,html,json,xml.etree.ElementTree as ET
src=open('counts.py').read(); exec(src[:src.index('# ---- Trump, Twitter')])
b=open('build_bot.py').read(); exec(b[b.index('def demoji'):b.index("for n,a in")])
ns={'t':'https://truthsocial.com/ns','a':'https://www.trumpstruth.org/rss-extensions'}; R=[]
for p in sorted(glob.glob('raw/feed/*.xml'))+glob.glob('day_*.xml'):
    r=ET.fromstring(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',open(p,errors='replace').read()))
    for it in r.iter('item'): R.append(dict(id=it.findtext('t:originalId',namespaces=ns),pt=it.findtext('pubDate'),ty=it.findtext('a:postType',namespaces=ns),rm=it.findtext('a:removed',namespaces=ns),desc=it.findtext('description') or ''))
f=pd.DataFrame(R).dropna(subset=['id']).drop_duplicates('id'); f['id']=f.id.astype('int64'); f['pt']=pd.to_datetime(f.pt,utc=True).dt.tz_localize(None); f['t']=pd.to_datetime(f.id//65536,unit='ms')
gap=(f.t-f.pt).dt.total_seconds().abs(); print('feed posts',len(f),f.t.min(),f.t.max(),f.ty.value_counts().to_dict(),'removed',(f.rm=='true').sum(),'clock vs ID max gap s',gap.max(),'>60s',(gap>60).sum()); f.loc[gap>60,'t']=f.pt
from own import own
f['text']=f.desc.map(own); 
c=pd.DataFrame(json.load(open('raw/cnn.json'))); c['id']=c.id.astype('int64'); c['t']=pd.to_datetime(c.id//65536,unit='ms'); m=c[~c.id.isin(f.id)]; print('CNN only',len(m),'feed only',(~f.id.isin(c.id)).sum())
raw=m.content.astype(str); m=m.assign(text=raw.map(own),ty=['repost' if re.match(r'\s*RT\s*@',re.sub(r'<[^>]+>','',v)) else 'quote' if re.match(r'\s*RT:',re.sub(r'<[^>]+>','',v)) else 'original' for v in raw],rm='')
T=flags(pd.concat([f[['id','t','text','ty','rm']],m[['id','t','text','ty','rm']]]).copy()); T['clean']=T.clean.map(demoji); T['has_text']=T.clean.str.contains(r'[A-Za-z0-9]'); drop=(T.ty=='repost')|((T.ty=='quote')&~T.has_text); print('dropped reposts/empty quotes',drop.sum()); T=T[~drop]; T['src']='truth'
W=pd.read_parquet('clean_Trump_Twitter.parquet'); W=W[~W.reply].assign(src='twitter'); E=pd.read_parquet('clean_Elon_to_Dec_2026.parquet'); E=E[~E.reply].assign(src='twitter')
A=pd.concat([W.assign(a='T'),T.assign(a='T'),E.assign(a='E')])[['a','id','t','clean','has_text','crypto','src']]; A=A[A.t<'2026-12-22 23:00'].sort_values('t'); A[['a','id']].to_parquet('own_ids.parquet'); A['m']=A.t.dt.floor('min')
A=A.sort_values(['a','m','crypto'],ascending=[1,1,0]).drop_duplicates(['a','m']).sort_values('t').reset_index(drop=True); A.to_parquet('posts.parquet')
print(A.groupby(['a','src']).agg(n=('id','size'),crypto=('crypto','sum'),first=('t','min'),last=('t','max')).to_string()); K=pd.read_parquet('bot/key.parquet'); x=A[(A.t>='2019-07-05')&(A.clean.str.findall(r"[A-Za-z0-9$#%']+").str.len()>=4)]; miss=x[~x.id.isin(K.id)]; gone=K[~K.id.isin(pd.read_parquet('own_ids.parquet').id)]; print('need extra labels',len(miss),miss.a.value_counts().to_dict(),'labelled but dropped',len(gone)); miss.to_parquet('bot/missing.parquet')
q=A[(A.a=='T')&A.crypto]; print('\n'.join(f'{str(t)[:16]} {c[:85]}' for t,c in zip(q.t,q.clean)))
