// Finding the one that fits among the 480 circuits of Aion-Kairos v0.6: proposals from a biased half are rejected, then all are searched.
// The one who chooses cannot say what fits, but knows it on sight, and can say one of the 32 answers that is different.
#include <omp.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define N 480
#define WD 8
#define V 20                       // the first views are followed one by one
#define KINDS 3                    // the five proposals: alike, scattered, any
#define WAYS 13                    // 0-2 nearest of the five; 3 search from the start; 4-6 reject and search; 7-9 the same without reasons; 10-12 reject, forget the reasons and search
typedef uint32_t u32; typedef uint64_t u64; typedef uint8_t u8;
static u32 S[N]; static u8 H[N][N], D[N][N]; static u64 ALL[WD], SAME[N][WD], ONES[32][WD], RING[2][N][33][WD]; static int SIZE[N]; static double WAIT[N];
static const int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}}, P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;
  const int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
static int common(const int*a,const int*b){int n=0;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n+=a[i]==b[k];return n;}
#define SET(b,j) ((b)[(j)>>6]|=1ull<<((j)&63))
#define HAS(b,j) ((b)[(j)>>6]>>((j)&63)&1)
#define EACH for(int w_=0;w_<WD;w_++)
void init(void){memset(SAME,0,sizeof SAME);memset(ONES,0,sizeof ONES);memset(RING,0,sizeof RING);memset(ALL,0,sizeof ALL);
  for(int j=0;j<N;j++){SET(ALL,j);S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}
    for(int q=0;q<32;q++)if(S[j]>>q&1)SET(ONES[q],j);}
  for(int i=0;i<N;i++){SIZE[i]=0;for(int j=0;j<N;j++){H[i][j]=__builtin_popcount(S[i]^S[j]);
      D[i][j]=4-common(P4[i/80],P4[j/80])-common(P5[i/8%10],P5[j/8%10])+__builtin_popcount((i%8)^(j%8));
      SET(RING[0][i][H[i][j]],j);SET(RING[1][i][D[i][j]],j);if(!H[i][j]){SET(SAME[i],j);SIZE[i]++;}}}
  // without reasons: how many wrong ones are seen, on average, before the one that fits (a kind of answer shared by s circuits comes first with s/(s+m))
  for(int i=0;i<N;i++){WAIT[i]=0;for(int j=0;j<N;j++)if(H[i][j])WAIT[i]+=1./(SIZE[j]+SIZE[i]);}}
static double U(u64*r){u64 z=*r+=0x9E3779B97F4A7C15ull;z=(z^z>>30)*0xBF58476D1CE4E5B9ull;z=(z^z>>27)*0x94D049BB133111EBull;return ((z^z>>31)>>11)*0x1p-53;}
static int count(const u64*b){int n=0;EACH n+=__builtin_popcountll(b[w_]);return n;}
static int pick(const u64*b,u64*r){int n=count(b);if(!n)return -1;int k=U(r)*n;EACH{int c=__builtin_popcountll(b[w_]);if(k<c){u64 x=b[w_];while(k--)x&=x-1;return w_*64+__builtin_ctzll(x);}k-=c;}return -1;}
typedef struct{int near,fresh;}Cfg;                    // nearness by 0 answers, 1 wiring and gates; fresh: say a place that has not been said yet, if there is one
typedef struct{double n,by[V+1],views,views2,missed[V+1],gap[V+1],hist[33],left_n,left;}Stat;   // for one way of choosing, and for targets inside or outside the 240
typedef struct{int target,reached,gap,seen,*log;u64 cand[WD];u32 said;double left;const Cfg*c;u64*r;}Run;
static void fits(Run*s,int q){int v=S[s->target]>>q&1;EACH s->cand[w_]&=v?ONES[q][w_]:~ONES[q][w_];}
// look at circuit c; 1 if it fits. reason: say one place where it is different and keep only what agrees with the target there
static int look(Run*s,Stat*o,int c,int reason){int q=-1;s->seen++;u32 df=S[c]^S[s->target];
  if(!df){s->reached=s->seen;s->gap=0;}
  else{if(H[c][s->target]<s->gap)s->gap=H[c][s->target];
    if(reason){u32 m=s->c->fresh&&(df&~s->said)?df&~s->said:df;int k=U(s->r)*__builtin_popcount(m);while(k--)m&=m-1;q=__builtin_ctz(m);s->said|=1u<<q;fits(s,q);}
    EACH s->cand[w_]&=~SAME[c][w_];}
  if(o&&s->seen<=V){if(s->reached)for(int v=s->seen;v<=V;v++)o->by[v]++;else{o->missed[s->seen]++;o->gap[s->seen]+=s->gap;if(s->seen==8)o->hist[s->gap]++;}}
  if(s->log){int*L=s->log+1+2*(s->seen-1);L[0]=c;L[1]=q;s->log[0]=s->seen;}
  return !df;}
static void start(Run*s,int t,const Cfg*c,u64*r,int*log){s->target=t;s->reached=s->seen=0;s->gap=99;s->said=0;s->left=-1;s->c=c;s->r=r;s->log=log;memcpy(s->cand,ALL,sizeof ALL);}
static void finish(Stat*o,double views){if(o){o->n++;o->views+=views;o->views2+=views*views;}}
static void trial(const Cfg*c,u64 seed,Stat*out,int*log){u64 r=seed;for(int i=0;i<3;i++)U(&r);
  int t=U(&r)*N,center=U(&r)*N,n=0;u64 mem[WD]={0};
  for(int d=0;d<33&&n<240;d++){u64 ring[WD];memcpy(ring,RING[c->near][center][d],sizeof ring);int k=count(ring);
    if(n+k<=240){EACH mem[w_]|=ring[w_];n+=k;}else while(n<240){int j=pick(ring,&r);ring[j>>6]&=~(1ull<<(j&63));SET(mem,j);n++;}}
  int inside=0;EACH inside|=(mem[w_]&SAME[t][w_])!=0;
  #define STAT(way) (out?&out[(way)*2+!inside]:0)
  #define LOG(way) (log?log+(way)*1000:0)
  Run s;start(&s,t,c,&r,LOG(3));Stat*o=STAT(3);
  while(!s.reached){if(s.seen==5)s.left=count(s.cand);look(&s,o,pick(s.cand,&r),1);}
  finish(o,s.reached);if(o&&s.left>=0){o->left_n++;o->left+=s.left;}
  int firstone=pick(mem,&r);
  for(int kind=0;kind<KINDS;kind++){int five[5]={firstone};u64 av[WD];u8 md[N];EACH av[w_]=mem[w_]&~SAME[firstone][w_];
    const u8(*nr)[N]=c->near?(const u8(*)[N])D:(const u8(*)[N])H;for(int j=0;j<N;j++)md[j]=nr[firstone][j];
    for(int k=1;k<5;k++){u64 m[WD]={0};
      if(kind==0){for(int d=0;d<33&&!count(m);d++)EACH m[w_]=RING[c->near][firstone][d][w_]&av[w_];}
      else if(kind==1){int best=-1;for(int j=0;j<N;j++)if(HAS(av,j)){if(md[j]>best){best=md[j];memset(m,0,sizeof m);}if(md[j]==best)SET(m,j);}}
      else memcpy(m,av,sizeof m);
      int j=five[k]=pick(m,&r);EACH av[w_]&=~SAME[j][w_];for(int i=0;i<N;i++)if(nr[j][i]<md[i])md[i]=nr[j][i];}
    for(int i=4;i>0;i--){int j=U(&r)*(i+1),x=five[i];five[i]=five[j];five[j]=x;}
    if(log)for(int k=0;k<5;k++)LOG(kind)[k]=five[k];
    int g=99,found=0;double gone=0;for(int k=0;k<5;k++){if(H[five[k]][t]<g)g=H[five[k]][t];if(!H[five[k]][t])found=k+1;else gone+=(double)SIZE[five[k]]/(SIZE[five[k]]+SIZE[t]);}
    o=STAT(kind);if(o){o->n++;o->views+=5;o->views2+=25;if(!g)o->by[8]++;else{o->missed[8]++;o->gap[8]+=g;o->hist[g]++;}}
    for(int way=0;way<3;way++){start(&s,t,c,&r,LOG(4+3*way+kind));o=STAT(4+3*way+kind);
      for(int k=0;k<5&&!s.reached;k++)look(&s,o,five[k],way!=1);
      if(way==2&&!s.reached){memcpy(s.cand,ALL,sizeof ALL);s.said=0;for(int k=0;k<5;k++)EACH s.cand[w_]&=~SAME[five[k]][w_];}
      if(!s.reached)s.left=count(s.cand);
      if(way==1){while(!s.reached&&s.seen<V)look(&s,o,pick(s.cand,&r),0);finish(o,found?found:5+WAIT[t]-gone+1);}
      else{while(!s.reached)look(&s,o,pick(s.cand,&r),1);finish(o,s.reached);}
      if(o&&s.left>=0){o->left_n++;o->left+=s.left;}}}}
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
