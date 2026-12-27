
// One state transition system, three projections (structure / operators / branches).
// 480 circuits of Aion-Kairos v0.6. Every truth x every first belief of A x every first belief of B.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
#define N 480
typedef uint32_t u32; typedef uint64_t u64; typedef uint8_t u8;
#define LOOK 0x0000FFFFu            // questions 0-15: what comes out
#define POKE 0xFFFF0000u            // questions 16-31: can an inner change flip it
static u32 CONSTQ=0;
u32 S[N]; u8 D[N][N]; static u64 RING[N][8][8], MQ[32][8]; static u32 CAN1[N][N],CAN0[N][N];
int ncls,CW[N],CREP[N]; u32 CS[N];
static int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}};
static int P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){ int z[5]; for(int i=0;i<4;i++) z[i]=x>>(3-i)&1;
  int*a=P4[j/80],*c=P5[j/8%10]; int p=op(z[a[0]],z[a[1]],j&4)^(k==1); z[4]=p; int q=op(z[c[0]],z[c[1]],j&2)^(k==2); return op(p,q,j&1);}
static int common(int*a,int*b){int n=0;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n+=a[i]==b[k];return n;}
void init(void){
  for(int j=0;j<N;j++){S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}
  memset(RING,0,sizeof RING);memset(MQ,0,sizeof MQ);
  for(int i=0;i<N;i++)for(int j=0;j<N;j++){D[i][j]=2-common(P4[i/80],P4[j/80])+2-common(P5[i/8%10],P5[j/8%10])+__builtin_popcount((i%8)^(j%8));
    RING[i][D[i][j]][j>>6]|=1ull<<(j&63);}
  for(int q=0;q<32;q++)for(int j=0;j<N;j++)if(S[j]>>q&1)MQ[q][j>>6]|=1ull<<(j&63);
  CONSTQ=0;for(int q=0;q<32;q++){int n=0;for(int j=0;j<N;j++)n+=S[j]>>q&1;if(n==0||n==N)CONSTQ|=1u<<q;}
  ncls=0;for(int j=0;j<N;j++){int c;for(c=0;c<ncls;c++)if(CS[c]==S[j])break;if(c==ncls){CS[c]=S[j];CW[c]=0;CREP[c]=j;ncls++;}CW[c]++;}
  // everything that can be built from the wires and gate types found in a or b
  #pragma omp parallel for schedule(dynamic)
  for(int a=0;a<N;a++)for(int b=0;b<N;b++){
    int m1=0,m2=0;int*p=P4[a/80],*q=P4[b/80];m1=1<<p[0]|1<<p[1]|1<<q[0]|1<<q[1];p=P5[a/8%10];q=P5[b/8%10];m2=1<<p[0]|1<<p[1]|1<<q[0]|1<<q[1];
    int diff=(a%8)^(b%8);u32 c1=0,c0=0;
    for(int i=0;i<6;i++){if((m1>>P4[i][0]&1)&&(m1>>P4[i][1]&1))for(int k=0;k<10;k++)if((m2>>P5[k][0]&1)&&(m2>>P5[k][1]&1))
      for(int t=0;t<8;t++)if(((t^(a%8))&~diff)==0){u32 s=S[i*80+k*8+t];c1|=s;c0|=~s;}}
    CAN1[a][b]=c1;CAN0[a][b]=c0;}
}
typedef struct{int speakers;   // bit t set: hand t+1 is B's
  int ops;      // 0 own, 1 back (swap in section 2, return), 2 both (swap, then each does both), 3 free
  int after;    // 0 stay, 1 once after each AB, 2 blind (once, record not checked), 3 always, 4 at hands 7 and 13 whenever the two agree
  int ab;       // bit 0/1/2: AB after hand 6/12/16
  int look,tie; // 0 both small-first, 1 B large-first
  int one;      // only pairs that start with the same circuit
  int skipconst;// habit skips questions every circuit answers alike
  int abrule;   // 0 middle, 1 A's circuit is taken, 2 B's circuit is taken
  int oddops;   // explicit operator per hand (bit t set: POKE) when ops==4
  int hfo;      // 1: the looking order and tie habit travel with the operator (full take-over of the other person)
  int useord;   // 1: looking orders come from ORD[person][kind][rank]
}Cond;
#define NS 20
typedef struct{u64 n,perfect,both[NS],one[NS],none[NS],two[NS],zany[NS],zall[NS],partner[16],kind[16][3],hit[16],hit2[16];
  u64 nz,zbits,zright,zfull,newRc,newRb,newWc,newWb,beyRc,beyRb,beyWc,beyWb,src[5],more,same,less,perf1,right1,kept,sec2[7],finboth,abnewR,abnewW,abn,lostb;}Acc;
static inline int first(const u64*r,const u64*p,int hi){
  if(!hi){for(int i=0;i<8;i++){u64 x=r[i]&p[i];if(x)return i*64+__builtin_ctzll(x);}}
  else for(int i=7;i>=0;i--){u64 x=r[i]&p[i];if(x)return i*64+63-__builtin_clzll(x);}
  return -1;}
static inline int nearest(int g,const u64*pool,int hi){for(int d=0;d<8;d++){int h=first(RING[g][d],pool,hi);if(h>=0)return h;}return -1;}
static u64 ALLP[8]={~0ull,~0ull,~0ull,~0ull,~0ull,~0ull,~0ull,0xFFFFFFFFull};
static inline int other(int g,const u64*pool,u32 mask,int hi){ // nearest circuit that answers something in mask differently
  for(int d=1;d<8;d++){
    if(!hi){for(int i=0;i<8;i++){u64 x=RING[g][d][i]&pool[i];while(x){int h=i*64+__builtin_ctzll(x);if((S[h]^S[g])&mask)return h;x&=x-1;}}}
    else for(int i=7;i>=0;i--){u64 x=RING[g][d][i]&pool[i];while(x){int b=63-__builtin_clzll(x),h=i*64+b;if((S[h]^S[g])&mask)return h;x&=~(1ull<<b);}}}
  return -1;}
static inline int middle(int a,int b,const u64*pool){
  if(S[a]==S[b])return a<b?a:b;
  int best=-1,bk=1<<30;for(int i=0;i<8;i++){u64 x=pool[i];while(x){int h=i*64+__builtin_ctzll(x);x&=x-1;int u=D[h][a],v=D[h][b];int k=(u+v)*16+abs(u-v);if(k<bk){bk=k;best=h;}}}
  return best;}
static u8 ORD[2][32];void setord(const int*o){for(int p=0;p<2;p++)for(int r=0;r<32;r++)ORD[p][r]=o[p*32+r];}
static inline int byorder(int p,u32 m){for(int r=0;r<32;r++)if(m>>ORD[p][r]&1)return ORD[p][r];return -1;}
static inline int opfor(const Cond*c,int t,int X){int sec=t<6?0:t<12?1:2,pos=(sec==0?t:sec==1?t-6:t-12)&1;
  if(c->ops==4)return c->oddops>>t&1;
  if(c->ops==0||c->ops==3)return X;
  if(sec<2||c->ops==1)return pos;           // first speaker looks, second pokes
  static const int f[4]={1,0,0,1};return f[t-12];}
int LOG[20][9];int LOGN;
static inline void snap(Acc*A,int s,u32 T,int*g,u32 Z,u64 w){u32 a=S[g[0]]^T,b=S[g[1]]^T;
  A->both[s]+=w*__builtin_popcount(~a&~b);A->one[s]+=w*__builtin_popcount(a^b);A->none[s]+=w*__builtin_popcount(a&b);
  A->two[s]+=w*(a!=b);A->zany[s]+=w*__builtin_popcount(Z&~(a&b));A->zall[s]+=w*__builtin_popcount(Z&~a&~b);}
static inline void credit(u32*cr,u32 T,int*g,u32 Z,u32 direct,int cause,u32*src){u32 r=Z&~((S[g[0]]^T)&(S[g[1]]^T))&~cr[0];if(r){cr[0]|=r;src[0]|=r&direct;src[cause]|=r&~direct;}}
static inline int run(const Cond*c,u32 T,int a0,int b0,u64 w,Acc*A,int log){
  int g[2]={a0,b0};u32 asked=0;u64 pool[8];memcpy(pool,ALLP,64);
  u32 Z=~(S[a0]^S[b0])&(S[a0]^T);u32 cr=0,src[5]={0,0,0,0,0};int sn=0,j1=-1,s2=0;u32 usedk[2]={0,0};
  if(A){snap(A,sn,T,g,Z,w);}
  sn++;
  for(int t=0;t<16;t++){
    int X=c->speakers>>t&1,own=opfor(c,t,X),o=own;u32 dom[2]={LOOK,POKE};int hl=X&c->look,ht=X&c->tie;
    u32 df=(S[g[0]]^S[g[1]])&~asked,dm=df&dom[o];int kind=0;
    if(!dm&&c->ops==3&&(df&dom[1-o])){o=1-o;dm=df&dom[o];}
    int may=(c->after==1||c->after==2)?((t==6&&(c->ab&1))||(t==12&&(c->ab&2))):c->after==3?t>=6:c->after==4?(t==6||t==12):0;
    if(!df&&may){const u64*pp=c->after==2?ALLP:pool;
      int h=other(g[X],pp,dom[o]&~asked,ht);
      if(h<0&&c->ops==3){h=other(g[X],pp,dom[1-o]&~asked,ht);if(h>=0)o=1-o;}
      if(h>=0){g[X]=h;kind=1;dm=(S[g[0]]^S[g[1]])&~asked&dom[o];credit(&cr,T,g,Z,0,3,src);}}
    if(!dm){o=own;kind=2;dm=dom[o]&~asked;if(c->skipconst&&(dm&~CONSTQ))dm&=~CONSTQ;}
    if(c->hfo)hl=o&c->look;
    int q=c->useord?byorder(c->hfo?o:X,dm):hl?31-__builtin_clz(dm):__builtin_ctz(dm);int v=T>>q&1;
    int bad0=(int)(S[g[0]]>>q&1)!=v,bad1=(int)(S[g[1]]>>q&1)!=v;
    asked|=1u<<q;for(int i=0;i<8;i++)pool[i]&=v?MQ[q][i]:~MQ[q][i];
    if(bad0)g[0]=nearest(g[0],pool,0);
    if(bad1)g[1]=nearest(g[1],pool,c->tie);
    credit(&cr,T,g,Z,1u<<q,1,src);
    int pk=o!=X;if(t>=6&&t<12)s2+=pk;if(t>=12)usedk[X]|=1u<<o;
    if(A){A->partner[t]+=w*pk;A->kind[t][kind]+=w;A->hit[t]+=w*(bad0||bad1);A->hit2[t]+=w*(bad0&&bad1);snap(A,sn,T,g,Z,w);}
    if(log){int*L=LOG[LOGN++];L[0]=t+1;L[1]=X;L[2]=o;L[3]=kind;L[4]=q;L[5]=v;L[6]=g[0];L[7]=g[1];L[8]=0;}
    sn++;
    int k=t==5?0:t==11?1:t==15?2:-1;
    if(k>=0){
      if(c->ab>>k&1){int m=c->abrule==0?middle(g[0],g[1],pool):g[c->abrule-1];
        if(A){u32 nw=~(S[g[0]]^S[g[1]])&(S[m]^S[g[0]]);A->abn+=w;A->abnewR+=w*__builtin_popcount(nw&~(S[m]^T));A->abnewW+=w*__builtin_popcount(nw&(S[m]^T));}
        g[0]=g[1]=m;credit(&cr,T,g,Z,0,2,src);}
      if(k==0)j1=__builtin_popcount(~(S[g[0]]^T)&~(S[g[1]]^T));
      if(A)snap(A,sn,T,g,Z,w);
      if(log){int*L=LOG[LOGN++];for(int i=0;i<9;i++)L[i]=-1;L[6]=g[0];L[7]=g[1];}
      sn++;
      if(A&&k==0){A->perf1+=w*(j1==32);A->right1+=w*j1;}
    }
  }
  if(A){int f=g[0];u32 sf=S[f],e=sf^T,nw=(sf^S[a0])&(sf^S[b0]);A->n+=w;A->perfect+=w*(e==0&&S[g[1]]==T);
    if(Z){A->nz+=w;A->zbits+=w*__builtin_popcount(Z);A->zright+=w*__builtin_popcount(Z&~e);A->zfull+=w*((Z&e)==0);for(int i=0;i<4;i++)A->src[i]+=w*__builtin_popcount(src[i]&~e);A->src[4]+=w*__builtin_popcount(Z&~e&~cr);}
    u32 nr=nw&~e,nb=nw&e;A->newRb+=w*__builtin_popcount(nr);A->newRc+=w*(nr!=0);A->newWb+=w*__builtin_popcount(nb);A->newWc+=w*(nb!=0);
    u32 by=(sf&~CAN1[a0][b0])|(~sf&~CAN0[a0][b0]);nr=by&~e;nb=by&e;A->beyRb+=w*__builtin_popcount(nr);A->beyRc+=w*(nr!=0);A->beyWb+=w*__builtin_popcount(nb);A->beyWc+=w*(nb!=0);
    int j3=32-__builtin_popcount(e);A->more+=w*(j3>j1);A->same+=w*(j3==j1);A->less+=w*(j3<j1);
    A->sec2[s2]+=w;A->finboth+=w*(usedk[0]==3&&usedk[1]==3);
    A->lostb+=w*__builtin_popcount(e&~((S[a0]^T)&(S[b0]^T)));}
  return g[0];}
// all truths, all pairs (step>1: every step-th pair, for quick looks)
void sweep(const Cond*c,int step,Acc*out){
  int nt=omp_get_max_threads();Acc*L=calloc(nt,sizeof(Acc));
  #pragma omp parallel for schedule(dynamic,1)
  for(int k=0;k<ncls;k++){Acc*A=&L[omp_get_thread_num()];
    if(c->one){for(int a=0;a<N;a++)run(c,CS[k],a,a,CW[k],A,0);}
    else for(int i=(k*7)%step;i<N*N;i+=step)run(c,CS[k],i/N,i%N,CW[k],A,0);}
  memset(out,0,sizeof(Acc));u64*o=(u64*)out;for(int t=0;t<nt;t++){u64*l=(u64*)&L[t];for(size_t i=0;i<sizeof(Acc)/8;i++)o[i]+=l[i];}
  free(L);}
int trace(const Cond*c,int w,int a0,int b0,int*buf){LOGN=0;int f=run(c,S[w],a0,b0,1,0,1);memcpy(buf,LOG,sizeof LOG);(void)f;return LOGN;}
size_t accsize(void){return sizeof(Acc);}
u32 constq(void){return CONSTQ;}
void closure(int a,int b,u32*o){o[0]=CAN1[a][b];o[1]=CAN0[a][b];}
