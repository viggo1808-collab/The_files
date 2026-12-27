/* Trendlines on closed bars only. Pass 1: draw, count touches, find breaks and bounces, remember the closest safety line.
   Pass 2: trade them minute by minute. World w=0 looks at highs (falling lines), w=1 at lows turned upside down (rising lines). */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define MT 12
typedef struct { int A, B, n, used, alive, T[MT]; double u0, s; } Line;
static inline double at(const Line *l, int t) { return l->u0 + l->s*(t - l->A); }
static int shares(const Line *a, const Line *b) { int k = 0; for (int i = 0; i < a->n; i++) for (int j = 0; j < b->n; j++) k += a->T[i] == b->T[j]; return k; }
