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
