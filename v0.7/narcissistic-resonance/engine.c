/* Everyone sees the same record and holds one answer that fits it. Only what they wish for differs.
   P answer patterns; dist[P*P] places where two patterns differ, out of 32; weight[P] circuits per pattern; bits[P] the 32 answers.
   Sums are whole numbers, so the result does not depend on the number of threads. */
#include <limits.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

enum { MAXP = 264, MAXN = 9, QUESTIONS = 32, ROUNDS = 33 };
enum { RIGHT = 100, DIFFERENT = 101, TOGETHER = 102 };   /* 0 to 4: wishes for rank; a tie for the best counts as wish/4 of a win. 0 above, 4 unbeaten */
enum { BLIND = 0, OPEN = 1, CAREFUL = 2, PLANNER = 3 };  /* what is asked when the answers are not split; PLANNER never looks at the answers */

typedef struct {
    int p;
    const uint8_t *dist, *weight;
    const uint32_t *bits;
    const int32_t *pattern_of;                            /* of each of the 480 circuits */
} World;

typedef struct {
    int n, fallback, people;                              /* people 0: nobody's answer is looked at when asking. 1: a split question at random. 2: the most even split */
    int last;                                             /* 1: the first person always chooses after everyone else */
    const int32_t *wish, *silent;
} Setup;

typedef struct {
    int64_t asked[ROUNDS];                                /* trials by number of questions needed */
    int64_t open[ROUNDS], agree[ROUNDS], anyone[ROUNDS], left[ROUNDS], split[ROUNDS], best[ROUNDS];
    int64_t top[ROUNDS][MAXN], beaten[ROUNDS][MAXN], error[ROUNDS][MAXN], nearest[ROUNDS][MAXN];
    int64_t square[2][3];                                 /* per trial, for the first person and for anyone: tops^2, rounds^2, tops*rounds */
} Sums;

static uint64_t mix(uint64_t z)
{
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9u;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBu;
    return z ^ (z >> 31);
}

static int below(uint64_t *s, int m)
{
    *s += 0x9E3779B97F4A7C15u;
    return (int)((double)(mix(*s) >> 11) * 0x1p-53 * m);
}

/* a circuit at random among the patterns marked ok */
static int pick(const World *g, const uint8_t *ok, uint64_t *s)
{
    int total = 0;
    for (int x = 0; x < g->p; x++)
        total += ok[x] ? g->weight[x] : 0;
    int r = below(s, total);
    for (int x = 0; x < g->p; x++)
        if (ok[x] && (r -= g->weight[x]) < 0)
            return x;
    return -1;
}

/* sum of mass[t] * min(d[t], nearest[t]) */
static int32_t errors(const uint8_t *restrict d, const uint8_t *restrict nearest, const uint8_t *restrict mass, int p)
{
    uint32_t v = 0;
    for (int t = 0; t < p; t++) {
        uint8_t e = d[t] < nearest[t] ? d[t] : nearest[t];
        v += (uint16_t)(mass[t] * e);
    }
    return (int32_t)v;
}

/* sum of win[t] where d[t] < nearest[t], and of tie[t] where they are equal */
static int32_t rank(const uint8_t *restrict d, const uint8_t *restrict nearest, const uint8_t *restrict win, const uint8_t *restrict tie, int p)
{
    uint32_t v = 0;
    for (int t = 0; t < p; t++) {
        uint8_t a = win[t] & (uint8_t)-(d[t] < nearest[t]), b = tie[t] & (uint8_t)-(d[t] == nearest[t]);
        v += (uint8_t)(a | b);
    }
    return (int32_t)v;
}

static int choose(const World *g, const uint8_t *alive, int wish, const int *held, const int32_t *silent, int n, int me, uint64_t *s)
{
    const int p = g->p;
    uint8_t nearest[MAXP], mass[MAXP], win[MAXP], tie[MAXP], ok[MAXP];
    int32_t value[MAXP];
    memset(nearest, 255, sizeof nearest);                 /* errors of the best of the others, if t is the truth */
    for (int j = 0; j < n; j++)
        if (j != me && !silent[j] && wish != RIGHT) {
            const uint8_t *restrict d = g->dist + held[j] * p;
            for (int t = 0; t < p; t++)
                nearest[t] = d[t] < nearest[t] ? d[t] : nearest[t];
        }
    for (int t = 0; t < p; t++) {
        mass[t] = alive[t] ? g->weight[t] : 0;
        win[t] = (uint8_t)(4 * mass[t]);
        tie[t] = (uint8_t)((wish < 5 ? wish : 0) * mass[t]);
    }
    int top = INT_MIN;
    for (int x = 0; x < p; x++) {
        if (!alive[x])
            continue;
        const uint8_t *d = g->dist + x * p;
        value[x] = wish == RIGHT || wish == TOGETHER ? -errors(d, nearest, mass, p) : wish == DIFFERENT ? nearest[x] : rank(d, nearest, win, tie, p);
        top = value[x] > top ? value[x] : top;
    }
    if (value[held[me]] == top)
        return held[me];
    for (int x = 0; x < p; x++)
        ok[x] = alive[x] && value[x] == top;
    return pick(g, ok, s);
}

static void shuffle(int *order, int n, int last, uint64_t *s)
{
    for (int i = 0; i < n; i++)
        order[i] = i;
    for (int i = n - 1; i > 0; i--) {
        int j = below(s, i + 1), x = order[i];
        order[i] = order[j];
        order[j] = x;
    }
    for (int i = 0; last && i < n - 1; i++)
        if (order[i] == 0) {
            order[i] = order[i + 1];
            order[i + 1] = 0;
        }
}

/* circuits left that answer 1 at each question, and the number of circuits left */
static int count(const World *g, const uint8_t *alive, int *ones)
{
    int total = 0;
    memset(ones, 0, QUESTIONS * sizeof *ones);
    for (int t = 0; t < g->p; t++)
        if (alive[t]) {
            total += g->weight[t];
            for (int q = 0; q < QUESTIONS; q++)
                ones[q] += (int)(g->bits[t] >> q & 1) * g->weight[t];
        }
    return total;
}

static int nth(uint32_t places, int k)
{
    for (int q = 0; q < QUESTIONS; q++)
        if (places >> q & 1 && k-- == 0)
            return q;
    return -1;
}

static int ask(const World *g, const uint8_t *alive, uint32_t splits, uint32_t asked, int common, int fallback, uint64_t *s)
{
    uint32_t places = splits;
    if (!places && fallback == BLIND)
        places = ~asked;
    else if (!places) {
        int ones[QUESTIONS], total = count(g, alive, ones), top = -1;
        for (int q = 0; q < QUESTIONS; q++) {
            if (ones[q] == 0 || ones[q] == total)
                continue;
            int v = 0;
            if (fallback == PLANNER)
                v = ones[q] < total - ones[q] ? ones[q] : total - ones[q];
            else if (fallback == CAREFUL)                 /* circuits left for which the common answer is wrong here */
                v = g->bits[common] >> q & 1 ? total - ones[q] : ones[q];
            if (v > top) {
                top = v;
                places = 0;
            }
            if (v == top)
                places |= 1u << q;
        }
    }
    return nth(places, below(s, __builtin_popcount(places)));
}

/* of the split questions, those that divide the people most evenly */
static uint32_t even(const World *g, uint32_t splits, const int *held, const int32_t *silent, int n)
{
    uint32_t places = 0;
    int top = 0;
    for (int q = 0; q < QUESTIONS; q++)
        if (splits >> q & 1) {
            int ones = 0, shown = 0;
            for (int i = 0; i < n; i++)
                if (!silent[i]) {
                    shown++;
                    ones += (int)(g->bits[held[i]] >> q & 1);
                }
            int v = ones < shown - ones ? ones : shown - ones;
            if (v > top) {
                top = v;
                places = 0;
            }
            if (v == top)
                places |= 1u << q;
        }
    return places;
}

/* the answer is heard by everyone. Returns the patterns left */
static int hear(const World *g, uint8_t *alive, int q, int truth, int *held, int n, uint64_t *s)
{
    int left = 0;
    for (int t = 0; t < g->p; t++) {
        alive[t] = alive[t] && !((g->bits[t] ^ g->bits[truth]) >> q & 1);
        left += alive[t];
    }
    for (int i = 0; i < n; i++)
        if (!alive[held[i]])
            held[i] = pick(g, alive, s);
    return left;
}

static void start(const World *g, uint8_t *alive, int *held, int n, uint64_t *s)
{
    memset(alive, 1, MAXP);
    for (int i = 0; i < n; i++)
        held[i] = g->pattern_of[below(s, 480)];
}

/* trace (may be null): per round, the answers held after choosing, then the question */
static void play(const World *g, const Setup *c, int truth, uint64_t s, Sums *z, int32_t *trace)
{
    const int n = c->n;
    int held[MAXN], order[MAXN], left = g->p, t = 0, rounds = 0, tops[2] = {0, 0};
    uint8_t alive[MAXP];
    uint32_t asked = 0;
    start(g, alive, held, n, &s);
    for (; left > 1; t++) {
        shuffle(order, n, c->last, &s);
        for (int k = 0; k < n; k++)
            held[order[k]] = choose(g, alive, c->wish[order[k]], held, c->silent, n, order[k], &s);
        int error[MAXN], best = INT_MAX, winners = 0;
        for (int i = 0; i < n; i++) {
            error[i] = g->dist[held[i] * g->p + truth];
            winners = error[i] < best ? 1 : winners + (error[i] == best);
            best = error[i] < best ? error[i] : best;
        }
        uint32_t ones = 0, zeros = 0;
        int common = -1;
        for (int i = 0; i < n; i++) {
            int near = QUESTIONS;
            for (int j = 0; j < n; j++)
                if (j != i && g->dist[held[i] * g->p + held[j]] < near)
                    near = g->dist[held[i] * g->p + held[j]];
            z->top[t][i] += error[i] == best && winners == 1;
            z->beaten[t][i] += error[i] > best;
            z->error[t][i] += error[i];
            z->nearest[t][i] += near;
            if (!c->silent[i]) {
                ones |= g->bits[held[i]];
                zeros |= ~g->bits[held[i]];
                common = held[i];
            }
        }
        uint32_t splits = ones & zeros;
        z->open[t]++;
        z->agree[t] += splits == 0;
        z->anyone[t] += winners == 1;
        z->left[t] += left;
        z->split[t] += __builtin_popcount(splits);
        z->best[t] += best;
        tops[0] += error[0] == best && winners == 1;
        tops[1] += winners == 1;
        rounds++;
        int q = ask(g, alive, c->people == 0 ? 0 : c->people == 1 ? splits : even(g, splits, held, c->silent, n), asked, common, c->fallback, &s);
        if (trace) {
            for (int i = 0; i < n; i++)
                *trace++ = held[i];
            *trace++ = q;
        }
        asked |= 1u << q;
        left = hear(g, alive, q, truth, held, n, &s);
    }
    z->asked[t]++;
    for (int k = 0; k < 2; k++) {
        z->square[k][0] += tops[k] * tops[k];
        z->square[k][1] += rounds * rounds;
        z->square[k][2] += tops[k] * rounds;
    }
}

static uint64_t seed_of(uint64_t seed, int64_t trial) { return mix(mix(seed) + (uint64_t)trial); }

int sums_size(void) { return (int)(sizeof(Sums) / sizeof(int64_t)); }

void simulate(int p, const uint8_t *dist, const uint8_t *weight, const uint32_t *bits, const int32_t *pattern_of, int n, const int32_t *wish,
              const int32_t *silent, int fallback, int people, int last, uint64_t seed, int reps, int64_t *out)
{
    const World g = {p, dist, weight, bits, pattern_of};
    const Setup c = {n, fallback, people, last, wish, silent};
    #pragma omp parallel
    {
        Sums z;
        memset(&z, 0, sizeof z);
        #pragma omp for schedule(dynamic, 64)
        for (int trial = 0; trial < 480 * reps; trial++)
            play(&g, &c, pattern_of[trial % 480], seed_of(seed, trial), &z, 0);
        #pragma omp critical
        for (int i = 0; i < sums_size(); i++)
            out[i] += ((const int64_t *)&z)[i];
    }
}

/* one trial, step by step, for the check */
void trace(int p, const uint8_t *dist, const uint8_t *weight, const uint32_t *bits, const int32_t *pattern_of, int n, const int32_t *wish,
           const int32_t *silent, int fallback, int people, int last, uint64_t seed, int trial, int32_t *steps)
{
    const World g = {p, dist, weight, bits, pattern_of};
    const Setup c = {n, fallback, people, last, wish, silent};
    Sums z;
    memset(&z, 0, sizeof z);
    play(&g, &c, pattern_of[trial % 480], seed_of(seed, trial), &z, steps);
}

/* No more questions: after `record` answers everyone chooses again and again until a whole pass changes nothing.
   out: trials with two or more patterns left, settled, passes used by the settled, settled with everyone alike, final distance to the closest other (sum over people), changes in the last pass of the unsettled */
void settle(int p, const uint8_t *dist, const uint8_t *weight, const uint32_t *bits, const int32_t *pattern_of, int n, const int32_t *wish,
            int record, int passes, uint64_t seed, int reps, int64_t *out)
{
    const World g = {p, dist, weight, bits, pattern_of};
    const int32_t silent[MAXN] = {0};
    int64_t a = 0, b = 0, c = 0, d = 0, e = 0, f = 0;
    #pragma omp parallel for schedule(dynamic, 8) reduction(+ : a, b, c, d, e, f)
    for (int trial = 0; trial < 480 * reps; trial++) {
        uint64_t s = seed_of(seed, trial);
        int held[MAXN], order[MAXN], left = p, truth = pattern_of[trial % 480], changes = 1, pass = 0;
        uint8_t alive[MAXP];
        start(&g, alive, held, n, &s);
        for (int t = 0; t < record && left > 1; t++)
            left = hear(&g, alive, ask(&g, alive, 0, 0, -1, OPEN, &s), truth, held, n, &s);
        if (left == 1)
            continue;
        for (; pass < passes && changes; pass++) {
            changes = 0;
            shuffle(order, n, 0, &s);
            for (int k = 0; k < n; k++) {
                int x = choose(&g, alive, wish[order[k]], held, silent, n, order[k], &s);
                changes += x != held[order[k]];
                held[order[k]] = x;
            }
        }
        int alike = 1;
        for (int i = 0; i < n; i++) {
            int near = QUESTIONS;
            for (int j = 0; j < n; j++)
                if (j != i && dist[held[i] * p + held[j]] < near)
                    near = dist[held[i] * p + held[j]];
            e += near;
            alike &= held[i] == held[0];
        }
        a++;
        b += !changes;
        c += changes ? 0 : pass;
        d += !changes && alike;
        f += changes;
    }
    const int64_t all[6] = {a, b, c, d, e, f};
    memcpy(out, all, sizeof all);
}

/* No record. out[a*p*p + b*p + x] is 1 if x is among the best answers when the others hold a and b (a == b: one other, or two alike) */
void replies(int p, const uint8_t *dist, const uint8_t *weight, int wish, uint8_t *out)
{
    #pragma omp parallel for schedule(dynamic, 4)
    for (int a = 0; a < p; a++)
        for (int b = 0; b < p; b++) {
            uint8_t nearest[MAXP], win[MAXP], tie[MAXP], *row = out + ((size_t)a * p + b) * p;
            int32_t value[MAXP], top = INT_MIN;
            for (int t = 0; t < p; t++) {
                uint8_t i = dist[a * p + t], j = dist[b * p + t];
                nearest[t] = i < j ? i : j;
                win[t] = (uint8_t)(4 * weight[t]);
                tie[t] = (uint8_t)(wish * weight[t]);
            }
            for (int x = 0; x < p; x++) {
                value[x] = rank(dist + x * p, nearest, win, tie, p);
                top = value[x] > top ? value[x] : top;
            }
            for (int x = 0; x < p; x++)
                row[x] = value[x] == top;
        }
}
