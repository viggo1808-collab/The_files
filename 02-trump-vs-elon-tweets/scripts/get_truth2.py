"""trumpstruth.org official RSS feed, by date window. Splits a window when it hits the 500 limit. One request at a time."""
import datetime as D,subprocess,time,os,re,sys
O='raw/feed'; 
def get(a,b):
    p=f'{O}/{a}_{b}.xml'
    if not os.path.exists(p):
        for k in range(5):
            r=subprocess.run(['curl','-sL','--compressed','-m','60','-w','%{http_code}','-o',p+'.t',f'https://www.trumpstruth.org/feed?start_date={a}&end_date={b}&limit=500'],capture_output=True,text=True)
            if r.stdout=='200' and '</rss>' in open(p+'.t',errors='replace').read()[-200:]: os.rename(p+'.t',p); break
            print('retry',a,b,r.stdout,flush=True); time.sleep(30*(k+1))
        else: print('FAILED',a,b,flush=True); return
        time.sleep(6)
    n=open(p,errors='replace').read().count('<item>')
    if n>=500 and a<b: m=a+(b-a)/2; os.rename(p,p.replace('.xml','.split')); get(a,m); get(m+D.timedelta(1),b)
    elif n>=500: print('DAY OVER LIMIT',a,flush=True)
a=D.date(2023,1,3)
while a<=D.date(2026,12,23): b=min(a+D.timedelta(13),D.date(2026,12,23)); get(a,b); a=b+D.timedelta(1)
print('DONE',flush=True)
