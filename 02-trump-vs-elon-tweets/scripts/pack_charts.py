"""Three still charts, black and red. Same numbers as the film."""
import sys,json,math; sys.path.insert(0,'scripts'); import cairocffi as cairo,numpy as np,datetime as D
from gfx import *
E=json.load(open('results/film_data.json')); W,H=1920,1080; BG=(.024,.024,.027); R_=(.90,.07,.10); WH=(.96,.95,.93); G=(.56,.55,.54); DG=(.20,.20,.21)
def page(title,sub,src):
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(s); c.set_source_rgb(*BG); c.paint(); text(c,96,128,title,'black',72,WH); text(c,96,182,sub,'text',32,(.74,.73,.71)); text(c,96,H-52,src,'type',25,(.62,.61,.60)); text(c,W-96,96,'THE BACKTEST FILES / FILE 02','bold',28,R_,align='r'); return s,c
def axes(c,x0,y0,x1,y1,ys,fy,lab):
    for v in ys: y=fy(v); line(c,x0,y,x1,y,DG,1.5); text(c,x0-18,y+10,lab(v),'label',27,G,align='r')
# 1 equity race
q=E['race']; d=[D.date.fromisoformat(x[:10]) for x in q['week']]; t0,t1=d[0].toordinal(),d[-1].toordinal(); s,c=page('THE EQUITY RACE','$10,000 each, one trade at a time, held one hour. Solid: before fees. Dashed: after 0.10% per side. Log scale.','Trump bot 5,323 trades, Elon bot 5,364. 5 Jul 2019 to 22 Dec 2026. Coin = median of 1,000 random bots.')
x0,x1,y0,y1=190,1500,240,930; fx=lambda o:x0+(x1-x0)*(o.toordinal()-t0)/(t1-t0); lo,hi=math.log10(.08),math.log10(30000); fy=lambda v:y1-(y1-y0)*(math.log10(max(v,.08))-lo)/(hi-lo)
axes(c,x0,y0,x1,y1,[.1,1,10,100,1000,10000],fy,lambda v:'$%s'%(f'{v:,.0f}' if v>=1 else '0.10'))
for y in range(2020,2027): x=fx(D.date(y,1,1)); line(c,x,y0,x,y1,(.12,.12,.13),1.5); text(c,x,y1+40,str(y),'label',27,G,align='c')
for k,col,w,ds in (('fee_T',R_,3,[10,7]),('fee_E',WH,3,[10,7]),('nofee_coin',G,3.5,None),('nofee_T',R_,5,None),('nofee_E',WH,5,None)):
    c.set_source_rgb(*col); c.set_line_width(w); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_dash(ds or []); [c.line_to(fx(a),fy(b)) for a,b in zip(d,q[k])]; c.stroke(); c.set_dash([])
def lab(y,big_,sm,col): text(c,1530,y,big_,'black',46,col); text(c,1530,y+30,sm,'label',25,col)
lab(258,'$12,977','Elon bot, no fees',WH); lab(338,'$8,705','coin, no fees',G); lab(418,'$5,829','Trump bot, no fees',R_); lab(842,'$0.28','Elon bot after fees',WH); lab(918,'$0.14','Trump bot after fees',R_); s.write_to_png('pack/charts/1 equity race.png')
# 2 average move after a post
s,c=page('AVERAGE MOVE AFTER A CRYPTO POST','Extra move in Bitcoin compared with a normal minute of the same month and hour. Direction ignored.','Trump 36 posts, Elon 33 posts about crypto. 14 Feb 2022 to 22 Dec 2026. Coinbase 1-minute prices.')
x0,x1,y0,y1=210,1480,250,930; fx=lambda m:x0+(x1-x0)*m/60; fy=lambda v:y1-(y1-y0)*v/.32; axes(c,x0,y0,x1,y1,[0,.05,.1,.15,.2,.25,.3],fy,lambda v:f'{v:.2f}%')
for m in (0,5,15,30,45,60): text(c,fx(m),y1+40,f'{m} min','label',27,G,align='c')
for k,col,nm in (('BTC_E',WH,'ELON'),('BTC_T',R_,'TRUMP')):
    z=E['after_crypto'][k]; P_=[(0,0)]+[(m,v) for m,v in zip(z['minute'],z['extra_pct']) if m<=60]; poly(c,[(fx(a),fy(b)) for a,b in P_],col,6); a,b=[p for p in P_ if p[0]==15][0]; c.arc(fx(a),fy(b),11,0,7); c.set_source_rgb(*col); c.fill(); text(c,fx(a)+(-14 if k=='BTC_E' else 16),fy(b)-26,f'+{b:.2f}% after 15 min','bold',34,col,align='r' if k=='BTC_E' else 'l'); text(c,x1+24,fy(P_[-1][1])+(14 if k=='BTC_T' else 14),nm,'black',46,col)
s.write_to_png('pack/charts/2 average move after a post.png')
# 3 impact by year
s,c=page('THE MAGIC THUMB, BY YEAR','Extra move in Dogecoin in the hour after an Elon post about crypto','Elon Musk, 80 own posts about crypto. 5 Jul 2019 to 22 Dec 2026. Binance and Coinbase 1-minute prices.')
Y=E['doge_years']; x0,x1,y0,y1=210,1824,260,900; fy=lambda v:y1-(y1-y0)*v/8.6; axes(c,x0,y0,x1,y1,[0,2,4,6,8],fy,lambda v:f'{v}%'); w=(x1-x0)/len(Y)
for i,z in enumerate(Y):
    x=x0+w*(i+.5); col=WH if i else R_; fill(c,x-62,fy(z['extra_pct']),124,y1-fy(z['extra_pct']),R_ if i==0 else mix(R_,DG,min(1,i/6))); text(c,x,fy(z['extra_pct'])-20,f"{z['extra_pct']:.1f}%",'black',52,WH,align='c'); text(c,x,y1+44,str(z['year']),'bold',34,WH,align='c'); text(c,x,y1+80,f"{z['n']} posts",'label',25,G,align='c')
s.write_to_png('pack/charts/3 impact by year.png')
