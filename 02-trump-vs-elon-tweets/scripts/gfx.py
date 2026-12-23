"""Vector drawing helpers on cairo with HarfBuzz-shaped text."""
import cairocffi as cairo, uharfbuzz as hb, math, functools, os, numpy as np
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts/')
F={'black':('BFXCBlack','xcblack.ttf'),'bold':('BFXCBold','xcbold.ttf'),'cond':('BFCond','cond.ttf'),'label':('BFLabel','label.ttf'),'text':('BFText','text.ttf'),'wide':('BFWide','wide.ttf'),
   'type':('BFType','type.ttf'),'typeb':('BFTypeB','typeb.ttf'),'nanum':('BFNanum','nanum.ttf'),'grace':('BFGrace','grace.ttf'),'reenie':('BFReenie','reenie.ttf'),'cav':('BFCav','cav.ttf'),'gochi':('BFGochi','gochi.ttf'),'inter':('BFInter','inter.ttf'),'mono':('BFMono','mono.ttf'),'monor':('BFMonoR','monor.ttf')}
INK=(.075,.07,.07); RED=(.80,.105,.135); PAPER=(.925,.917,.895); WHITE=(.95,.945,.93); GREY=(.42,.41,.40); PALE=(.70,.69,.67)
@functools.lru_cache(None)
def _hb(k):
    face=hb.Face(hb.Blob.from_file_path(FD+F[k][1])); return hb.Font(face), face.upem
@functools.lru_cache(8000)
def shape(txt,k):
    font,upem=_hb(k); b=hb.Buffer(); b.add_str(txt); b.guess_segment_properties(); hb.shape(font,b,{'kern':True,'liga':False,'tnum':k in('black','bold','cond','label','text')})
    x=0; out=[]
    for i,p in zip(b.glyph_infos,b.glyph_positions): out.append((i.codepoint,(x+p.x_offset)/upem,-p.y_offset/upem,i.cluster)); x+=p.x_advance
    return tuple(out), x/upem
def width(txt,k,size,track=0): return shape(txt,k)[1]*size+track*size*max(0,len(txt)-1)
_fo=cairo.FontOptions(); _fo.set_hint_style(cairo.HINT_STYLE_NONE); _fo.set_hint_metrics(cairo.HINT_METRICS_OFF); _fo.set_antialias(cairo.ANTIALIAS_GRAY)
def text(c,x,y,txt,k='type',size=30,col=INK,a=1.0,align='l',track=0,n=None,path=False):
    """n = number of characters shown (typing)."""
    if not txt or a<=0: return 0
    g,w=shape(txt,k); w=w*size+track*size*max(0,len(txt)-1)
    if align=='c': x-=w/2
    elif align=='r': x-=w
    if n is not None and n<=0: return w
    gl=[(i,x+px*size+ci*track*size,y+py*size) for i,px,py,ci in g if n is None or ci<n]
    c.select_font_face(F[k][0]); c.set_font_size(size); c.set_font_options(_fo)
    if len(col)==3: c.set_source_rgba(*col,a)
    else: c.set_source_rgba(*col[:3],col[3]*a)
    if path: c.glyph_path(gl)
    else: c.show_glyphs(gl)
    return w
def fit(txt,k,w,mx=9999):
    return min(mx,w/shape(txt,k)[1])
def fill(c,x,y,w,h,col,a=1): c.set_source_rgba(*col,a); c.rectangle(x,y,w,h); c.fill()
def line(c,x0,y0,x1,y1,col=INK,w=2,a=1,dash=None,cap='butt'):
    c.set_source_rgba(*col,a); c.set_line_width(w); c.set_line_cap({'butt':cairo.LINE_CAP_BUTT,'round':cairo.LINE_CAP_ROUND}[cap]); c.set_dash(dash or []); c.move_to(x0,y0); c.line_to(x1,y1); c.stroke(); c.set_dash([])
def poly(c,pts,col=INK,w=3,a=1,join=True):
    if len(pts)<2: return
    c.set_source_rgba(*col,a); c.set_line_width(w); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.stroke()
def clamp(x,a=0.,b=1.): return a if x<a else b if x>b else x
def P(t,a,b): return clamp((t-a)/(b-a)) if b>a else float(t>=a)
def eo(x): return 1-(1-x)**3
def eo5(x): return 1-(1-x)**5
def ei(x): return x**3
def eio(x): return x*x*x*(x*(6*x-15)+10)
def lerp(a,b,x): return a+(b-a)*x
def mix(a,b,x): return tuple(lerp(p,q,x) for p,q in zip(a,b))
# ---- red pen: a pressure-varying stroke built as one filled outline
def _outline(pts,w0,seed):
    P_=np.asarray(pts,float); d=np.gradient(P_,axis=0); L=np.hypot(d[:,0],d[:,1])+1e-6; n=np.c_[-d[:,1]/L,d[:,0]/L]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))]; T=s[-1]+1e-6
    w=w0*(.80+.16*np.sin(s/ (w0*9)+seed)+.10*np.sin(s/(w0*3.7)+2.1*seed)); u=s/T; w=w*np.clip(u*T/(w0*2.2)+.35,0,1)*np.clip((T-s)/(w0*4)+.25,0,1)
    return np.r_[P_+n*w[:,None]/2,(P_-n*w[:,None]/2)[::-1]]
def pen(c,pts,p=1.0,w=8,col=RED,a=.93,seed=1.0):
    """Draw the first fraction p of a stroke."""
    if p<=0: return
    pts=np.asarray(pts,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]; m=s<=p*s[-1]+1e-6; q=pts[m]
    if len(q)<3: return
    o=_outline(q,w,seed); c.set_source_rgba(*col,a); c.move_to(*o[0])
    for v in o[1:]: c.line_to(*v)
    c.close_path(); c.fill()
def hand_line(x0,y0,x1,y1,amp=3,seed=0,n=60):
    u=np.linspace(0,1,n); r=np.random.default_rng(int(seed*97)+5); f=r.uniform(.6,1.4,3); ph=r.uniform(0,6.28,3)
    off=amp*(np.sin(u*5*f[0]+ph[0])+.5*np.sin(u*11*f[1]+ph[1])); L=math.hypot(x1-x0,y1-y0)+1e-6; nx,ny=-(y1-y0)/L,(x1-x0)/L
    return np.c_[x0+(x1-x0)*u+nx*off, y0+(y1-y0)*u+ny*off]
def ring(cx,cy,rx,ry,seed=0,turns=1.13,start=-2.3,n=150):
    r=np.random.default_rng(int(seed*31)+3); a=start+np.linspace(0,1,n)*2*math.pi*turns; k=1+.035*np.sin(a*2+r.uniform(0,6))+.022*np.sin(a*3+r.uniform(0,6))+np.linspace(-.02,.06,n)
    return np.c_[cx+rx*k*np.cos(a), cy+ry*k*np.sin(a)+np.linspace(-ry*.04,ry*.05,n)]
def arrow(c,pts,p,w=7,head=30,col=RED,seed=1):
    pen(c,pts,min(1,p/.75),w,col,seed=seed)
    if p>.75:
        q=(p-.75)/.25; e=np.asarray(pts[-1]); d=e-np.asarray(pts[-9]); ang=math.atan2(d[1],d[0])
        for i,s in enumerate((2.55,-2.55)):
            k=clamp(q*2-i); 
            if k>0: pen(c,hand_line(e[0],e[1],e[0]+head*k*math.cos(ang+s),e[1]+head*k*math.sin(ang+s),.6,seed+i,12),1,w*.95,col,seed=seed+i)
def write(c,x,y,txt,p,size=70,col=RED,k='nanum',a=.95,align='l',rot=0):
    """Handwriting revealed left to right."""
    if p<=0: return
    c.save(); c.translate(x,y); c.rotate(rot); w=width(txt,k,size); ox={'l':0,'c':-w/2,'r':-w}[align]
    if p<1: c.rectangle(ox-size*.2,-size*1.2,(w+size*.4)*p,size*1.9); c.clip()
    c.set_line_width(size*.035); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgba(*col,a); text(c,ox,0,txt,k,size,col,a,path=True); c.set_source_rgba(*col,a); c.fill_preserve(); c.stroke(); c.restore()
def marker(c,x,y,w,h,p,col=(.95,.20,.24),a=.42,seed=0):
    """Highlighter swipe (multiply)."""
    if p<=0: return
    c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY); c.set_source_rgba(1-(1-col[0])*a*1.0,1-(1-col[1])*a*1.7 if a<.6 else col[1],1-(1-col[2])*a*1.7 if a<.6 else col[2],1)
    r=np.random.default_rng(int(seed)+1); e=r.uniform(-.05,.05,8)*h; W=w*p
    c.move_to(x-4,y+e[0]); c.line_to(x+W*.5,y+e[1]); c.line_to(x+W+h*.10,y+e[2]+h*.02); c.line_to(x+W-h*.06,y+h+e[3]); c.line_to(x+W*.4,y+h+e[4]); c.line_to(x-7,y+h+e[5]); c.close_path(); c.fill(); c.restore()
