// SMT divergence engine. Short side only: longs are run on mirrored prices.
// gcc -O3 -march=native -shared -fPIC smt.c -o libsmt.so -lm
#include <math.h>
#include <string.h>
#define TICK 0.25
#define NCOL 26
#define MAXB 1400
typedef struct { int tf, n, tol, look, alive, W0, W1, X, expiry, mid, setup, through, delay, stopbuf; double R; } P;
enum { NONE, SMT_N, SMT_E, AGREE };

static int ishigh(const double*h, int i, int n, int N){           // swing high: above the n before, not below the n after
  if(i<n || i+n>=N) return 0;
  for(int k=1;k<=n;k++) if(h[i-k]>=h[i] || h[i+k]>h[i]) return 0;
  return 1; }
static int islow(const double*l, int i, int n, int N){
  if(i<n || i+n>=N) return 0;
  for(int k=1;k<=n;k++) if(l[i-k]<=l[i] || l[i+k]<l[i]) return 0;
  return 1; }
static double rtick(double x){ return round(x/TICK)*TICK; }

int scan(int S, const long*off1, const int*m1, const double*o1, const double*h1, const double*l1, const double*c1,
         const long*off, const int*tm, const double*No, const double*Nh, const double*Nl, const double*Nc,
         const double*Eh, const long*e1, const double*lev /*S x 4: NQ pdh, NQ onh, ES pdh, ES onh*/, const P*p, double*out, int maxout){
  int nout=0; int n=p->n;
  static int pi[MAXB], pj[MAXB]; static char nh[MAXB], eh[MAXB], nl[MAXB];
  for(int s=0;s<S;s++){
    long a=off[s]; int N=(int)(off[s+1]-a); if(N<30) continue;
    const double *o=No+a,*h=Nh+a,*l=Nl+a,*c=Nc+a,*E=Eh+a; const int*T=tm+a;
    for(int i=0;i<N;i++){ nh[i]=ishigh(h,i,n,N); eh[i]=ishigh(E,i,n,N); nl[i]=islow(l,i,n,N); }
    int np=0;
    for(int i=0;i<N;i++) if(nh[i]){ int best=-1;
      for(int d=0;d<=p->tol && best<0;d++){ if(i-d>=0&&eh[i-d]) best=i-d; else if(i+d<N&&eh[i+d]) best=i+d; }
      if(best>=0){ pi[np]=i; pj[np]=best; np++; } }
    for(int t=14;t<N;t++){
      int sig=T[t]+p->tf; if(sig<p->W0 || sig>p->W1) continue;
      int b=t-11; for(int k=t-10;k<=t;k++) if(h[k]>h[b]) b=k;      // high of the last 12 bars
      // --- SMT state, known at the close of bar t
      int state=NONE,bL=-1,oi=-1,oj=-1,key=0; double Mn=0,Me=0; int bN=-1,bE=-1;
      for(int q=np-1;q>=0;q--){ int i=pi[q],j=pj[q],hi=i>j?i:j, st=hi+n+1; if(st>t) continue; if(t-i>p->look) break;
        bN=st; bE=st; for(int k=st+1;k<=t;k++){ if(h[k]>h[bN]) bN=k; if(E[k]>E[bE]) bE=k; }
        Mn=h[bN]; Me=E[bE]; int xN=Mn>h[i], xE=Me>E[j]; if(!xN&&!xE) continue;
        int lead = xN? bN : bE; if(t-lead<=p->alive){ state = xN&&xE?AGREE:(xN?SMT_N:SMT_E); bL=lead; oi=i; oj=j;
          const double*L=lev+4*s; const double*X = (state==SMT_E)?E:h; double pd=(state==SMT_E)?L[2]:L[0], on=(state==SMT_E)?L[3]:L[1], M=(state==SMT_E)?Me:Mn;
          double b0=-1e18,b1=-1e18; for(int k=0;k<st;k++){ if(X[k]>b0) b0=X[k]; if(T[k]>=510&&X[k]>b1) b1=X[k]; }
          if(pd==pd && M>pd && b0<=pd) key=1; if(on==on && M>on && b1<=on) key=1; }
        break; }
      // --- setup
      double lo=0,hi=0; int r0=-1,r1=-1, need=-1, mkt=0, ok=0;
      if(p->setup==1){ if(state!=NONE && t==bL+n){ ok=1; mkt=1; need=bL; r0=bL; } }
      else if(p->setup==2){ if(t-2>=b && l[t-2]>h[t] && c[t-1]<o[t-1]){ ok=1; lo=h[t]; hi=l[t-2]; r0=t-2; r1=t; need=t-2; } }
      else if(p->setup==3 && b<t){
        for(int g=t-14;g<=t-3;g++){ if(g<0||g+1>b) continue; if(!(h[g]<l[g+2] && c[g+1]>o[g+1])) continue;
          if(!(c[t]<h[g])) continue; int first=1; for(int k=g+2;k<t;k++) if(c[k]<h[g]){first=0;break;} if(!first) continue;
          if(!ok || h[g]<lo){ ok=1; lo=h[g]; hi=l[g+2]; r0=g; r1=g+2; need=t-1; } } }
      else if(p->setup==4 && b<t){
        int pl=-1; for(int k=(b-1<t-n?b-1:t-n);k>=0&&t-k<=p->look;k--) if(nl[k]){pl=k;break;}
        if(pl>=0 && c[t]<l[pl]){ int first=1; for(int k=b;k<t;k++) if(c[k]<l[pl]){first=0;break;}
          if(first) for(int q=b;q>=b-5&&q>=0;q--) if(c[q]>o[q]){ if(o[q]>c[t]){ ok=1; lo=o[q]; hi=c[q]; r0=q; r1=pl; need=t-1; } break; } } }
      else if(p->setup==5 && b<t){
        for(int i=b-n-1;i>=0&&t-i<=p->look;i--) if(nh[i]){ if(!(h[b]>h[i])) break; int top=1; for(int k=i+n+1;k<=t;k++) if(h[k]>h[b]){top=0;break;} if(!top) break;
          int pl=i+1; for(int k=i+2;k<=b;k++) if(l[k]<l[pl]) pl=k;
          for(int q=pl;q>=i;q--) if(c[q]<o[q]){ if(c[t]<l[q]){ int first=1; for(int k=b;k<t;k++) if(c[k]<l[q]){first=0;break;}
            if(first){ ok=1; lo=c[q]; hi=o[q]; r0=q; r1=i; need=t-1; } } break; }
          break; } }
      if(!ok) continue;
      if(state!=NONE && need<bL) state=NONE+4;                    // the setup started before the extreme: not on this leg
      double stop=h[b]+p->stopbuf*TICK, ent=p->mid?rtick((lo+hi)/2):lo;
      long k0=e1[a+t], kend=off1[s+1]; int until=sig+p->expiry; if(until>p->W1) until=p->W1;
      if(p->delay){ while(k0<kend && m1[k0]<sig+p->delay*p->tf) k0++; until+=0; }
      long f=-1;
      if(mkt){ if(k0<kend && m1[k0]<p->W1){ f=k0; ent=o1[k0]; } }
      else for(long k=k0;k<kend&&m1[k]<until;k++) if(h1[k]>=ent+p->through*TICK){ f=k; break; }
      double risk=stop-ent; if(risk<=0) continue;
      double tgt=ent-p->R*risk, ex=0; long xk=-1; int why=-1;      // why: 0 stop, 1 target, 2 time
      if(f>=0){ for(long k=f;k<kend;k++){ if(m1[k]>=p->X){ex=o1[k];why=2;xk=k;break;} if(h1[k]>=stop){ex=stop;why=0;xk=k;break;} if(k>f&&l1[k]<=tgt){ex=tgt;why=1;xk=k;break;} }
        if(why<0){ xk=kend-1; ex=c1[xk]; why=2; } }
      if(nout>=maxout) return -1;
      double*z=out+(long)NCOL*nout++; double atr=0; int na=0; for(int k=t-49;k<=t;k++) if(k>=0){atr+=h[k]-l[k];na++;} atr/=na;
      // forward moves from the signal, in the short direction
      double base=(k0<kend)?o1[k0]:NAN, fw[4]={NAN,NAN,NAN,NAN}; int H[4]={15,30,60,120}; double mx=-1e18; int cur=0;
      if(k0<kend) for(long k=k0;k<kend&&cur<4;k++){ while(cur<4&&m1[k]>=sig+H[cur]){fw[cur]=base-o1[k];cur++;} if(m1[k]<sig+60&&h1[k]>mx) mx=h1[k]; }
      double surv=(mx<=h[b])?1:0;
      double r[NCOL]={s,t,sig,state,key,bL,oi,oj,b,ent,stop,tgt,f>=0?m1[f]:-9999,xk>=0?m1[xk]:-9999,ex,why,risk,f>=0?ent-ex:NAN,mkt,r0,r1,atr,fw[0],fw[1],fw[2],fw[3]};
      memcpy(z,r,sizeof r); z[18]=surv; (void)mkt;
    } }
  return nout; }
