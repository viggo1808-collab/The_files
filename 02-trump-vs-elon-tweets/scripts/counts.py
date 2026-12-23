import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,re,json,html,glob
import xml.etree.ElementTree as ET
KW=re.compile(r"\b(bitcoins?|btc|crypto\w*|dogecoin\w*|ethereum|eth|altcoins?|stablecoins?|blockchain|digital assets?|satoshi|hodl|memecoins?|meme coins?|nfts?|xrp|solana|cardano|coinbase|binance|cbdc|central bank digital currency|genius act|strategic reserve|shib(a inu)?|world liberty|wlfi)\b|\$(doge|btc|eth|trump|melania|sol|xrp|ada|shib)\b",re.I)
DG=re.compile(r"\bdoge\b",re.I)
clean=lambda x: re.sub(r'\s+',' ',re.sub(r'https?://\S+|pic\.twitter\.com/\S+','',html.unescape(re.sub(r'<[^>]+>',' ',str(x) if x==x else '')))).strip()
def flags(d):
    d['clean']=d.text.map(clean); d['words']=d.clean.str.replace(r'(@\w+\s*)+','',regex=True).str.strip(); d['has_text']=d.words.str.contains(r'[A-Za-z0-9]',regex=True); nh=d.clean.str.replace(r'@\w+','',regex=True); k=nh.str.contains(KW); dg=nh.str.contains(DG)
    d['doge_coin']=dg&(d.t<'2024-08-19'); d['doge_dept']=dg&(d.t>='2024-08-19')&~k; d['crypto']=k|d.doge_coin; return d
# ---- Trump, Twitter: exact time from the tweet ID
x=pd.read_parquet('raw/trump_tw.parquet').drop_duplicates('id'); i=x.id>1e16; x['t']=x.datetime; x.loc[i,'t']=pd.to_datetime(x.id[i]//2**22+1288834974657,unit='ms').astype(x.t.dtype); bad=(abs((x.t-x.datetime).dt.total_seconds())>60).sum()
rt=x.is_retweet|x.text.str.match(r'RT @'); tw=flags(x[~rt].copy()); tw['reply']=tw.text.str.match(r'\.?@\w'); print('TRUMP TWITTER raw',len(x),'reposts',rt.sum(),'kept',len(tw),tw.t.min(),tw.t.max(),'clock fixed by ID',bad)
# ---- Trump, Truth Social (CNN copy for now)
c=pd.DataFrame(json.load(open('raw/cnn.json'))); c['id']=c.id.astype('int64'); c['t']=pd.to_datetime(c.created_at).dt.tz_localize(None); idt=pd.to_datetime(c.id//65536,unit='ms'); print('TS clock vs ID (s):',(c.t-idt).dt.total_seconds().abs().describe()[['50%','max']].to_dict(),'dups',c.id.duplicated().sum()); c['text']=c.content
# ---- the official feed windows fetched so far
R=[]; ns={'t':'https://truthsocial.com/ns','a':'https://www.trumpstruth.org/rss-extensions'}; W=[]
for p in sorted(glob.glob('raw/feed/*.xml')):
    s=re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',open(p,errors='replace').read()); r=ET.fromstring(s); W.append(p.split('/')[-1][:-4])
    for it in r.iter('item'): R.append(dict(id=it.findtext('t:originalId',namespaces=ns),t=it.findtext('pubDate'),ty=it.findtext('a:postType',namespaces=ns),title=it.findtext('title')))
f=pd.DataFrame(R); f['t']=pd.to_datetime(f.t,utc=True).dt.tz_localize(None); f=f.dropna(subset=['id']); f['id']=f.id.astype('int64'); f=f.drop_duplicates('id'); m=f.merge(c[['id','t','text']],on='id',how='left',suffixes=('','_c')); print('feed so far',len(f),f.t.min(),f.t.max(),f.ty.value_counts().to_dict(),'also in CNN',m.t_c.notna().sum(),'max clock gap s',(m.t-m.t_c).dt.total_seconds().abs().max()); cc=c[(c.t>=f.t.min())&(c.t<=f.t.max())]; print('CNN same window',len(cc),'missing from feed',(~cc.id.isin(f.id)).sum())
m['cr']=m.text.astype(str).str.contains(r'^(?:<p>)?\s*(?:<[^>]+>)*\s*RT[ :@]',regex=True); print(pd.crosstab(m.ty,m.cr)); print(m[(m.ty=='reblog')].text.astype(str).str[:110].head(4).tolist()); print(m[(m.ty=='quote')].text.astype(str).str[:110].head(4).tolist())
cl=c.text.astype(str).map(clean); plain=cl.str.match(r'RT\s*@'); qt=c.text.astype(str).map(lambda v:re.sub(r'<[^>]+>',' ',v)).str.match(r'\s*RT:'); body=c.text.astype(str).map(lambda v:clean(re.sub(r'^\s*RT:\s*https?://truthsocial\.com/users/[^/\s]+/statuses/\d+','',re.sub(r'<[^>]+>',' ',v)))); c.loc[qt,'text']=body[qt]; empty=qt&~body.str.contains(r'[A-Za-z0-9]'); r=plain|empty; print('plain reposts',plain.sum(),'quotes',qt.sum(),'quotes without comment (dropped)',empty.sum()); ts=flags(c[~r].copy()); ts['reply']=False; print('TRUTH raw',len(c),'reposts',r.sum(),'kept',len(ts),ts.t.min(),ts.t.max())
# ---- Elon
e=pd.read_pickle('cmj.pkl').rename(columns={'Id':'id','Text':'text'}); s=e.id>1e16; e.loc[s,'t']=pd.to_datetime(e.id[s]//2**22+1288834974657,unit='ms').astype(e.t.dtype); q=e.rt; el=flags(e[~q].copy()); print('ELON full raw',len(e),'reposts',q.sum(),'kept',len(el),el.t.min(),el.t.max()); z=el[el.t<'2025-01-24 23:59']; print('to Jan 24 2025',len(z))
D={'Trump, Twitter':tw,'Trump, Truth Social':ts,'Elon to 24 Jan 2025':z,'Elon to Dec 2026':el}
rows=[]
for n,d in D.items():
    b=d[d.t>='2015-07-20']; g=d[d.t>='2019-07-05']; o=~d.reply
    rows.append(dict(who=n,first=str(d.t.min())[:10],last=str(d.t.max())[:10],posts=len(d),orig=int(o.sum()),replies=int(d.reply.sum()),no_text=int((~d.has_text).sum()),crypto=int(d.crypto.sum()),crypto_orig=int((d.crypto&o).sum()),with_btc=len(b),btc_crypto=int(b.crypto.sum()),with_doge=len(g),doge_coin_posts=int(d.clean.str.contains(r'\bdoge(?:coin)?\b',case=False).where(~d.doge_dept,False).sum()),doge_dept=int(d.doge_dept.sum())))
T=pd.DataFrame(rows); print(T.T.to_string()); 
Y=pd.DataFrame({n:d.groupby(d.t.dt.year).size() for n,d in D.items()}).fillna(0).astype(int); C=pd.DataFrame({n:d[d.crypto].groupby(d.t.dt.year).size() for n,d in D.items()}).fillna(0).astype(int); print(Y.to_string()); print(C.to_string())
for n,d in D.items(): d[['id','t','text','clean','reply','has_text','crypto','doge_dept']].to_parquet('clean_'+re.sub(r'\W+','_',n)+'.parquet')
T.to_json('counts.json',orient='records'); 
