// Two people and the 480 circuits of Aion-Kairos v0.6, the rules of v0.7/mutual-blindness. A run is a list of events:
// one person's question, a question asked together, or a joint answer (AB). The same engine as series-and-parallel/engine.c;
// QUESTION_ONLY is the separate exploratory control: use the alternative to choose q without adopting it.
#include <omp.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define N 480
#define EV 24
typedef uint32_t u32; typedef uint64_t u64; typedef uint8_t u8;
#define LOOK 0x0000FFFFu            // questions 0-15: what comes out
#define POKE 0xFFFF0000u            // questions 16-31: can an inner change flip it
enum {ASK, REOPEN, TOGETHER, TOGETHER_RANGE, AB, QUESTION_ONLY};
u32 S[N]; u8 D[N][N]; static u64 RING[N][8][8], MQ[32][8]; static u32 CONSTQ; static int ncls, CW[N]; static u32 CS[N];
static const int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}}, P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;
  const int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
static int common(const int*a,const int*b){int n=0;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n+=a[i]==b[k];return n;}
void init(void){
  memset(RING,0,sizeof RING);memset(MQ,0,sizeof MQ);CONSTQ=0;ncls=0;
  for(int j=0;j<N;j++){S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}
  for(int i=0;i<N;i++)for(int j=0;j<N;j++){D[i][j]=4-common(P4[i/80],P4[j/80])-common(P5[i/8%10],P5[j/8%10])+__builtin_popcount((i%8)^(j%8));RING[i][D[i][j]][j>>6]|=1ull<<(j&63);}
  for(int q=0;q<32;q++){int n=0;for(int j=0;j<N;j++)if(S[j]>>q&1){n++;MQ[q][j>>6]|=1ull<<(j&63);}if(n==0||n==N)CONSTQ|=1u<<q;}
  for(int j=0;j<N;j++){int c=0;while(c<ncls&&CS[c]!=S[j])c++;if(c==ncls){CS[ncls]=S[j];CW[ncls++]=0;}CW[c]++;}}
typedef struct{int n,what[EV],who[EV],kind[EV];}Plan;                       // kind 0 look, 1 poke
typedef struct{u64 n,perfect,both[EV],one[EV],none[EV],differ[EV],why[EV][5],hit[EV],hit2[EV],agree[EV],fresh[EV],opened[EV],found[EV],times[3];}Acc;
static u8 ORD[3][32];                                                       // looking orders of A, of B, and the one they share
void setord(const int*o){for(int p=0;p<3;p++)for(int r=0;r<32;r++)ORD[p][r]=o[p*32+r];}
static inline int first(int p,u32 m){for(int r=0;r<32;r++)if(m>>ORD[p][r]&1)return ORD[p][r];return -1;}
static inline int nearest(int g,const u64*pool){for(int d=0;d<8;d++)for(int i=0;i<8;i++){u64 x=RING[g][d][i]&pool[i];if(x)return i*64+__builtin_ctzll(x);}return -1;}
static inline int other(int g,const u64*pool,u32 mask){                     // nearest circuit that fits the record and answers something in mask differently
  for(int d=1;d<8;d++)for(int i=0;i<8;i++){u64 x=RING[g][d][i]&pool[i];while(x){int h=i*64+__builtin_ctzll(x);if((S[h]^S[g])&mask)return h;x&=x-1;}}
  return -1;
}
static inline int middle(int a,int b,const u64*pool){if(S[a]==S[b])return a<b?a:b;
  int best=-1,bk=1<<30;for(int i=0;i<8;i++){u64 x=pool[i];while(x){int h=i*64+__builtin_ctzll(x);x&=x-1;int u=D[h][a],v=D[h][b],k=(u+v)*16+abs(u-v);if(k<bk){bk=k;best=h;}}}return best;}
static inline void snap(Acc*A,int s,u32 truth,const int*g,u64 w){u32 a=S[g[0]]^truth,b=S[g[1]]^truth;
  A->both[s]+=w*__builtin_popcount(~a&~b);A->one[s]+=w*__builtin_popcount(a^b);A->none[s]+=w*__builtin_popcount(a&b);A->differ[s]+=w*(a!=b);}
static void run(const Plan*c,u32 truth,int a0,int b0,u64 w,Acc*A,int*log){
  int g[2]={a0,b0},times=0;u32 asked=0;u64 pool[8];memset(pool,255,sizeof pool);pool[7]=0xFFFFFFFFull;
  if(A)snap(A,0,truth,g,w);
  for(int e=0;e<c->n;e++){int what=c->what[e],X=c->who[e],why=-1,q=-1,v=-1;
    if(what==AB)g[0]=g[1]=middle(g[0],g[1],pool);
    else{u32 dom=c->kind[e]?POKE:LOOK,df=(S[g[0]]^S[g[1]])&~asked,m;
      if(what==TOGETHER || what==TOGETHER_RANGE){u32 same=~asked&~df;m=what==TOGETHER?same:same&dom;if(!m)m=same;if(m&~CONSTQ)m&=~CONSTQ;if(m){why=3;q=first(what==TOGETHER?2:X,m);}}
      if(A)A->agree[e+1]+=w*!df;
      if(q<0){m=df&dom;why=0;
        if (!df && (what == REOPEN || what == QUESTION_ONLY)) {
          int h = other(g[X], pool, dom & ~asked);
          if (h >= 0) {
            // Both policies ask from this proposed disagreement. Only REOPEN
            // retains the alternative for the subsequent update on the answer.
            u32 fresh = S[h] ^ S[g[!X]];
            m = fresh & ~asked & dom;
            if (what == REOPEN) g[X] = h;
            why = 1;
            times++;
            if (A) {
              A->fresh[e+1] += w * __builtin_popcount(fresh);
              A->opened[e+1] += w * __builtin_popcount(fresh & (S[g[!X]] ^ truth));
            }
          }
        }
        if(!m){why=2;m=dom&~asked;if(m&~CONSTQ)m&=~CONSTQ;}
        q=first(X,m);}
      v=truth>>q&1;int bad0=(int)(S[g[0]]>>q&1)!=v,bad1=(int)(S[g[1]]>>q&1)!=v;asked|=1u<<q;
      for(int i=0;i<8;i++)pool[i]&=v?MQ[q][i]:~MQ[q][i];
      if(bad0)g[0]=nearest(g[0],pool);
      if(bad1)g[1]=nearest(g[1],pool);
      if(A){A->why[e+1][why]+=w;A->hit[e+1]+=w*(bad0||bad1);A->hit2[e+1]+=w*(bad0&&bad1);A->found[e+1]+=w*(why==1&&(X?bad0:bad1));}}
    if(A)snap(A,e+1,truth,g,w);
    if(log){int*L=log+e*5;L[0]=why;L[1]=q;L[2]=v;L[3]=g[0];L[4]=g[1];}}
  if(A){A->times[times]+=w;A->n+=w;A->perfect+=w*(S[g[0]]==truth&&S[g[1]]==truth);}}
// every true circuit, every step-th pair of first beliefs (the same pairs as mutual-blindness/engine.c)
void sweep(const Plan*c,int step,Acc*out){int nt=omp_get_max_threads();Acc*L=calloc(nt,sizeof(Acc));
  #pragma omp parallel for schedule(dynamic,1)
  for(int k=0;k<ncls;k++)for(int i=(k*7)%step;i<N*N;i+=step)run(c,CS[k],i/N,i%N,CW[k],&L[omp_get_thread_num()],0);
  memset(out,0,sizeof(Acc));for(int t=0;t<nt;t++)for(size_t i=0;i<sizeof(Acc)/8;i++)((u64*)out)[i]+=((u64*)&L[t])[i];free(L);}
void trace(const Plan*c,int w,int a0,int b0,int*log){run(c,S[w],a0,b0,1,0,log);}
int accsize(void){return sizeof(Acc);} int plansize(void){return sizeof(Plan);} u32 constq(void){return CONSTQ;}
