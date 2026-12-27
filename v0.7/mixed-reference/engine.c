// Keeping one place that fits and changing all the rest, or mending one place that does not fit: a search among the 480 circuits of Aion-Kairos v0.6.
// The one who chooses knows what fits only on sight. Every rejected circuit gives one of the 32 answers: a place where it is wrong, or a place where it is right.
#include <math.h>
#include <omp.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define N 480
#define WD 8
#define V 20                                   // the first looks are followed one by one
#define STARTS 3                               // no proposals, five alike, five scattered
#define CLUES 2                                // 0 a place that is wrong, 1 a place that fits
#define PICKS 7                                // what to look at next: 0 like the rejected ones, 1 any, 2 unlike them, 3 the likeliest one; 4-6 = 0-2 with the rarest place told
#define WAYS (STARTS*CLUES*PICKS)
typedef uint32_t u32; typedef uint64_t u64; typedef uint8_t u8; typedef uint16_t u16; typedef int32_t i32;
static u32 S[N], KNOWN; static u8 H[N][N], D[N][N]; static u64 ALL[WD], SAME[N][WD], ONES[32][WD], RING[2][N][33][WD]; static int SIZE[N], SHARE[32][2]; static i32 COST[2][N][N], PRIOR[N];
static const int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}}, P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;
  const int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
static int common(const int*a,const int*b){int n=0;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n+=a[i]==b[k];return n;}
#define SET(b,j) ((b)[(j)>>6]|=1ull<<((j)&63))
#define HAS(b,j) ((b)[(j)>>6]>>((j)&63)&1)
#define EACH for(int w_=0;w_<WD;w_++)
static i32 lg(int x){return (i32)lround(1e6*log(x));}
void init(void){memset(SAME,0,sizeof SAME);memset(ONES,0,sizeof ONES);memset(RING,0,sizeof RING);memset(ALL,0,sizeof ALL);memset(SHARE,0,sizeof SHARE);
  for(int j=0;j<N;j++){SET(ALL,j);S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}
    for(int q=0;q<32;q++){SHARE[q][S[j]>>q&1]++;if(S[j]>>q&1)SET(ONES[q],j);}}
  KNOWN=0;for(int q=0;q<32;q++)if(SHARE[q][0]&&SHARE[q][1])KNOWN|=1u<<q;                       // two places have the same answer in every circuit
  int k=__builtin_popcount(KNOWN);
  for(int i=0;i<N;i++){SIZE[i]=0;for(int j=0;j<N;j++){H[i][j]=__builtin_popcount(S[i]^S[j]);
      D[i][j]=4-common(P4[i/80],P4[j/80])-common(P5[i/8%10],P5[j/8%10])+__builtin_popcount((i%8)^(j%8));
      SET(RING[0][i][H[i][j]],j);SET(RING[1][i][D[i][j]],j);if(!H[i][j]){SET(SAME[i],j);SIZE[i]++;}
      COST[0][i][j]=H[i][j]?lg(H[i][j]):0;COST[1][i][j]=k>H[i][j]?lg(k-H[i][j]):0;}             // one place out of that many was told
    PRIOR[i]=lg(SIZE[i]);}}
static double U(u64*r){u64 z=*r+=0x9E3779B97F4A7C15ull;z=(z^z>>30)*0xBF58476D1CE4E5B9ull;z=(z^z>>27)*0x94D049BB133111EBull;return ((z^z>>31)>>11)*0x1p-53;}
static int count(const u64*b){int n=0;EACH n+=__builtin_popcountll(b[w_]);return n;}
static int pick(const u64*b,u64*r){int n=count(b);if(!n)return -1;int k=U(r)*n;EACH{int c=__builtin_popcountll(b[w_]);if(k<c){u64 x=b[w_];while(k--)x&=x-1;return w_*64+__builtin_ctzll(x);}k-=c;}return -1;}
typedef struct{int near,fresh,make;}Cfg;               // nearness by 0 answers, 1 wiring and gates; fresh: tell a place that has not been told yet, if there is one; make: only the next look goes by wiring and gates
typedef struct{double n,by[V+1],views,views2,missed[V+1],gap[V+1],left_n,left,side_n,side;}Stat;   // for one way of searching, and for targets inside or outside the 240
typedef struct{int target,reached,gap,seen,*log;u64 cand[WD];u32 told;double left,side;u16 far[N];i32 cost[N];const Cfg*c;u64*r;}Run;
// look at circuit c; 1 if it fits. Otherwise one place is told, and only what has the target's answer there stays
static int look(Run*s,Stat*o,int c,int clue,int rarest){int q=-1;s->seen++;u32 df=S[c]^S[s->target];
  if(!df){s->reached=s->seen;s->gap=0;}
  else{if(H[c][s->target]<s->gap)s->gap=H[c][s->target];
    u32 m=clue?~df&KNOWN:df;if((rarest||s->c->fresh)&&(m&~s->told))m&=~s->told;
    if(rarest){int best=N+1;u32 k=0;for(u32 x=m;x;x&=x-1){int p=__builtin_ctz(x),n=SHARE[p][S[s->target]>>p&1];if(n<best){best=n;k=0;}if(n==best)k|=1u<<p;}m=k;}
    int k=U(s->r)*__builtin_popcount(m);while(k--)m&=m-1;q=__builtin_ctz(m);s->told|=1u<<q;
    int v=S[s->target]>>q&1;EACH s->cand[w_]&=(v?ONES[q][w_]:~ONES[q][w_])&~SAME[c][w_];
    const u8*h=s->c->near||s->c->make?D[c]:H[c];const i32*t=COST[clue][c];for(int j=0;j<N;j++)s->far[j]+=h[j];for(int j=0;j<N;j++)s->cost[j]+=t[j];}
  if(o&&s->seen<=V){if(s->reached)for(int v=s->seen;v<=V;v++)o->by[v]++;else{o->missed[s->seen]++;o->gap[s->seen]+=s->gap;}}
  if(s->log&&s->seen<500){int*L=s->log+1+2*(s->seen-1);L[0]=c;L[1]=q;s->log[0]=s->seen;}
  return !df;}
static int next(Run*s,int way){if(way==1)return pick(s->cand,s->r);
  u64 b[WD]={0};int best=1<<30;EACH for(u64 x=s->cand[w_];x;x&=x-1){int j=w_*64+__builtin_ctzll(x),v=way==0?s->far[j]:way==2?-s->far[j]:s->cost[j]-PRIOR[j];
    if(v<best){best=v;memset(b,0,sizeof b);}if(v==best)SET(b,j);}
  return pick(b,s->r);}
// where j stands among those that still fit: 0 most like the rejected ones, 1 least like them
static double side(const Run*s,int j){double n=0,k=0;EACH for(u64 x=s->cand[w_];x;x&=x-1){int i=w_*64+__builtin_ctzll(x);if(H[i][j]){n++;k+=s->far[i]<s->far[j]?1:s->far[i]==s->far[j]?.5:0;}}return n?k/n:-1;}
static void start(Run*s,int t,const Cfg*c,u64*r,int*log){memset(s,0,sizeof*s);s->target=t;s->gap=99;s->left=s->side=-1;s->c=c;s->r=r;s->log=log;memcpy(s->cand,ALL,sizeof ALL);}
static void trial(const Cfg*c,u64 seed,Stat*out,int*log){u64 r=seed;for(int i=0;i<3;i++)U(&r);
  int t=U(&r)*N,center=U(&r)*N,n=0;u64 mem[WD]={0};
  for(int d=0;d<33&&n<240;d++){u64 ring[WD];memcpy(ring,RING[c->near][center][d],sizeof ring);int k=count(ring);
    if(n+k<=240){EACH mem[w_]|=ring[w_];n+=k;}else while(n<240){int j=pick(ring,&r);ring[j>>6]&=~(1ull<<(j&63));SET(mem,j);n++;}}
  int inside=0;EACH inside|=(mem[w_]&SAME[t][w_])!=0;
  int first=pick(mem,&r),five[STARTS][5];
  for(int kind=1;kind<STARTS;kind++){int*f=five[kind];f[0]=first;u64 av[WD];u8 md[N];EACH av[w_]=mem[w_]&~SAME[first][w_];
    const u8(*nr)[N]=c->near?(const u8(*)[N])D:(const u8(*)[N])H;for(int j=0;j<N;j++)md[j]=nr[first][j];
    for(int k=1;k<5;k++){u64 m[WD]={0};
      if(kind==1){for(int d=0;d<33&&!count(m);d++)EACH m[w_]=RING[c->near][first][d][w_]&av[w_];}
      else{int best=-1;for(int j=0;j<N;j++)if(HAS(av,j)){if(md[j]>best){best=md[j];memset(m,0,sizeof m);}if(md[j]==best)SET(m,j);}}
      int j=f[k]=pick(m,&r);EACH av[w_]&=~SAME[j][w_];for(int i=0;i<N;i++)if(nr[j][i]<md[i])md[i]=nr[j][i];}
    for(int i=4;i>0;i--){int j=U(&r)*(i+1),x=f[i];f[i]=f[j];f[j]=x;}}
  for(int st=0;st<STARTS;st++)for(int clue=0;clue<CLUES;clue++)for(int rarest=0;rarest<2;rarest++){
    Run base;start(&base,t,c,&r,0);Stat before[2]={0};int blog[16]={0};if(log)base.log=blog;           // the proposals and their clues are the same for every way of going on
    if(st)for(int k=0;k<5&&!base.reached;k++)look(&base,before,five[st][k],clue,rarest);
    if(st&&!base.reached)base.left=count(base.cand);
    for(int way=0;way<(rarest?3:4);way++){int id=((st*CLUES+clue)*PICKS)+way+4*rarest;Stat*o=out?&out[id*2+!inside]:0;Run s=base;
      s.log=log?log+id*1000:0;if(log)memcpy(s.log,blog,sizeof blog);
      if(o)for(size_t i=0;i<sizeof(Stat)/sizeof(double);i++)((double*)o)[i]+=((double*)before)[i];
      while(!s.reached){if(!st&&s.seen==5)s.left=count(s.cand);int j=next(&s,way);if(s.seen==5&&way==3)s.side=side(&s,j);look(&s,o,j,clue,rarest);}
      if(o){o->n++;o->views+=s.reached;o->views2+=(double)s.reached*s.reached;if(s.left>=0){o->left_n++;o->left+=s.left;}if(s.side>=0){o->side_n++;o->side+=s.side;}}}}}
void sweep(const Cfg*c,long n,u64 seed,Stat*out){memset(out,0,sizeof(Stat)*WAYS*2);
  #pragma omp parallel
  {Stat*o=calloc(WAYS*2,sizeof(Stat));
  #pragma omp for schedule(static)
  for(long i=0;i<n;i++)trial(c,seed*1000003ull+i*7919ull,o,0);
  #pragma omp critical
  for(size_t i=0;i<sizeof(Stat)*WAYS*2/sizeof(double);i++)((double*)out)[i]+=((double*)o)[i];
  free(o);}}
void one(const Cfg*c,u64 seed,Stat*out,int*log){memset(out,0,sizeof(Stat)*WAYS*2);trial(c,seed,out,log);}
int statsize(void){return sizeof(Stat);}
int ways(void){return WAYS;}
