/* Trendlines on closed bars only. Pass 1: draw, count touches, find breaks and bounces, remember the closest safety line.
   Pass 2: trade them minute by minute. World w=0 looks at highs (falling lines), w=1 at lows turned upside down (rising lines). */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define MT 12
typedef struct { int A, B, n, used, alive, T[MT]; double u0, s; } Line;
static inline double at(const Line *l, int t) { return l->u0 + l->s*(t - l->A); }
static int shares(const Line *a, const Line *b) { int k = 0; for (int i = 0; i < a->n; i++) for (int j = 0; j < b->n; j++) k += a->T[i] == b->T[j]; return k; }
/* ev: rows of 8 = bar, world, type (0 close break, 1 intrabar break, 2 bounce), touches, A, B, line value, slope.  safe: per bar and world: value at t+1, slope, A, B (nan if none) */
int draw(int n, const double *H, const double *L, const double *C, const double *atr, int k, double tol, int gap, int week, int look, int mmin, int mmax, int type, double *ev, int cap, double *safe) {
  int ne = 0;
  for (int w = 0; w < 2; w++) {
    double *u = malloc(n*sizeof(double)), *c = malloc(n*sizeof(double)); int *sw = malloc(n*sizeof(int)), ns = 0; Line *X = malloc(200000*sizeof(Line)); int nx = 0;
    for (int i = 0; i < n; i++) { u[i] = w ? -L[i] : H[i]; c[i] = w ? -C[i] : C[i]; }
    for (int t = 0; t < n; t++) {
      double *sf = safe + (t*2 + w)*4; sf[0] = sf[1] = sf[2] = sf[3] = NAN; if (isnan(atr[t])) continue;
      /* intrabar events use lines known before this bar */
      if (type == 1 || type == 2) { int b = -1;
        for (int i = 0; i < nx; i++) { Line *l = X + i; if (l->used || l->n < mmin || l->n > mmax || t - l->A < week) continue; double v = at(l, t);
          if (type == 1 ? (u[t] > v && c[t-1] <= v) : (u[t] >= v && c[t-1] < v)) if (b < 0 || v < at(X + b, t)) b = i; }
        if (b >= 0) { Line r = X[b]; if (ne < cap) { double *e = ev + 8*ne++; e[0] = t; e[1] = w; e[2] = type; e[3] = r.n; e[4] = r.A; e[5] = r.B; e[6] = at(&r, t); e[7] = r.s; }
          for (int i = 0; i < nx; i++) if (shares(&r, X + i) >= 2) X[i].used = 1; } }
      /* closed bar: breaks, pokes, age */
      int b = -1; static Line br[4096]; int nb = 0;
      for (int i = 0; i < nx; i++) { Line *l = X + i; double v = at(l, t); l->alive = 1;
        if (c[t] > v) { l->alive = 0; if (type == 0 && !l->used && l->n >= mmin && l->n <= mmax && t + 1 - l->A >= week && nb < 4096) { br[nb] = *l; if (b < 0 || l->n > br[b].n || (l->n == br[b].n && l->A < br[b].A)) b = nb; nb++; } }
        else if (u[t] > v + tol*atr[t] || t + 1 - l->A > look) l->alive = 0; }
      if (b >= 0) { Line r = br[b]; if (ne < cap) { double *e = ev + 8*ne++; e[0] = t; e[1] = w; e[2] = 0; e[3] = r.n; e[4] = r.A; e[5] = r.B; e[6] = at(&r, t); e[7] = r.s; }
        for (int j = 0; j < nb; j++) for (int i = 0; i < nx; i++) if (X[i].alive && shares(br + j, X + i) >= 2) X[i].used = 1; }
      int m = 0; for (int i = 0; i < nx; i++) if (X[i].alive) X[m++] = X[i]; nx = m;
      /* a new swing is known k bars later */
      int p = t - k; if (p >= k) { int ok = 1; for (int j = 1; j <= k && ok; j++) if (!(u[p] > u[p-j]) || !(u[p] >= u[p+j])) ok = 0;
        if (ok && !isnan(atr[p])) {
          for (int i = 0; i < nx; i++) { Line *l = X + i; if (p - l->T[l->n-1] >= gap && fabs(u[p] - at(l, p)) <= tol*atr[p] && l->n < MT) l->T[l->n++] = p; }
          for (int q = ns - 1; q >= 0; q--) { int A = sw[q]; if (t + 1 - A > look) break; if (p - A < gap || !(u[A] > u[p])) continue;
            Line l; l.A = A; l.B = p; l.u0 = u[A]; l.s = (u[p] - u[A])/(p - A); l.used = 0; l.alive = 1; int good = 1;
            for (int j = A + 1; j <= t && good; j++) { double v = at(&l, j); if (j != p && (c[j] > v || u[j] > v + tol*atr[j])) good = 0; else if (j == p && c[j] > v) good = 0; }
            if (!good) continue; l.n = 1; l.T[0] = A;
            for (int r = q + 1; r < ns; r++) { int j = sw[r]; if (j - l.T[l.n-1] >= gap && p - j >= gap && fabs(u[j] - at(&l, j)) <= tol*atr[j] && l.n < MT - 1) l.T[l.n++] = j; }
            l.T[l.n++] = p; X[nx++] = l; }
          sw[ns++] = p; } }
      /* closest valid line for the next bar */
      int z = -1; for (int i = 0; i < nx; i++) { double v = at(X + i, t + 1); if (v > c[t] && (z < 0 || v < at(X + z, t + 1))) z = i; }
      if (z >= 0) { sf[0] = at(X + z, t + 1); sf[1] = X[z].s; sf[2] = X[z].A; sf[3] = X[z].B; }
    }
    free(u); free(c); free(sw); free(X);
  }
  return ne;
}
/* one trade from minute m0 of bar b0. side +1/-1. returns exit reason: 1 stop 2 close through 3 target 4 end of data. all prices in side*price */
static int run(int n, const int *st, const int *en, const double *o, const double *h, const double *l, const double *C, const double *atr, const double *safe, int side, int b0, int m0, double entry, double stop, double lv, double ls, double buf, int trail, double target, double hard, int *xb, int *xm, double *xp) {
  int w = side > 0 ? 1 : 0; /* safety line of a long is a rising line: world 1, value = -price */
  double S = stop, V = lv; /* V: line price*side at bar b */
  for (int b = b0; b < n; b++) {
    for (int m = b == b0 ? m0 : st[b]; m < en[b]; m++) {
      double lo = side > 0 ? l[m] : -h[m], hi = side > 0 ? h[m] : -l[m], op = side*o[m];
      if (trail != 2) { if (m > m0 && op <= S) { *xb = b; *xm = m; *xp = op; return 1; } if (lo <= S) { *xb = b; *xm = m; *xp = S; return 1; } }
      if (target > 0 && m > m0 && op >= target) { *xb = b; *xm = m; *xp = op; return 3; } if (target > 0 && hi >= target) { *xb = b; *xm = m; *xp = target; return 3; }
    }
    double cl = side*C[b];
    if (trail == 2 || hard > 0) { double lim = V; if (cl < lim) { if (b + 1 >= n) break; *xb = b + 1; *xm = st[b+1]; *xp = side*o[st[b+1]]; return 2; } }
    V += ls; /* the line on the next bar */
    if (hard > 0) { double q = safe[(b*2 + w)*4]; if (trail == 0 && !isnan(q) && -q > V && -q < cl) { V = -q; ls = -safe[(b*2 + w)*4 + 1]; } if (V - hard > S) S = V - hard; }
    else { double cand = V < cl ? V : -INFINITY; if (trail != 1) { double q = safe[(b*2 + w)*4]; if (!isnan(q)) { double g = -q; if (g > cand && g < cl) { cand = g; if (trail == 2 || g > V) { V = g; ls = -safe[(b*2 + w)*4 + 1]; } } } }
      if (trail != 2) { double ns = cand - buf*atr[b]; if (ns > S) S = ns; } }
  }
  *xb = n - 1; *xm = en[n-1] - 1; *xp = side*C[n-1]; return 4;
}
