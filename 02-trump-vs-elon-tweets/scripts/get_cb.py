"""Coinbase Exchange public candles, 1-minute. ~9 requests/s in total. Resumable: one file per coin and day-block."""
import requests,threading,queue,time,os,sys,json,datetime as D,numpy as np
O='px/cb'; os.makedirs(O,exist_ok=True); START=dict(BTC='2015-02-01',DOGE='2021-06-03',ETH='2016-05-18'); END=D.datetime(2026,12,23)
Q=queue.Queue(); lock=threading.Lock(); nxt=[0.]
def slot():
    with lock: t=max(time.time(),nxt[0]); nxt[0]=t+1/9.0
    time.sleep(max(0,t-time.time()))
def work():
    s=requests.Session()
    while True:
        try: c,a=Q.get_nowait()
        except queue.Empty: return
        p=f'{O}/{c}_{a:%Y%m%d}.npy'
        if os.path.exists(p): continue
        rows=[]; t=a; e=min(a+D.timedelta(days=5),END); ok=True
        while t<e:
            u=min(t+D.timedelta(minutes=299),e-D.timedelta(minutes=1))
            for k in range(8):
                slot()
                try:
                    r=s.get(f'https://api.exchange.coinbase.com/products/{c}-USD/candles',params=dict(granularity=60,start=t.isoformat()+'Z',end=u.isoformat()+'Z'),timeout=20)
                    if r.status_code==200: rows+=r.json(); break
                    time.sleep(1.5*(k+1))
                except Exception: time.sleep(1.5*(k+1))
            else: ok=False; print('FAIL',c,t,flush=True)
            t=u+D.timedelta(minutes=1)
        if ok: x=np.array(rows,float).reshape(-1,6); x=x[np.argsort(x[:,0])]; np.save(p,x)
for c in ('BTC','DOGE','ETH'):
    a=D.datetime.fromisoformat(START[c])
    while a<END: Q.put((c,a)); a+=D.timedelta(days=5)
N=Q.qsize(); T=[threading.Thread(target=work) for _ in range(14)]; [t.start() for t in T]; t0=time.time()
while any(t.is_alive() for t in T): time.sleep(60); print(round((time.time()-t0)/60,1),'min left',Q.qsize(),'of',N,flush=True)
print('DONE',flush=True)
