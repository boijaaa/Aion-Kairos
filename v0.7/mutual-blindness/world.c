// Same rules as engine.c, written again for any number of inputs (NI=4: the 480 circuits, NI=5: 1,200 circuits).
// Rule changes: -DBY_ANSWERS (repair by fewest changed answers), -DTAKE=0|1 (AB takes A's or B's circuit), -DKEEPCONST, -DHIGHTIES
// Cases are drawn with a fixed random stream; looking orders are handed in from outside.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
#ifndef NI
#define NI 5
#endif
#ifdef BY_ANSWERS
#define NL 33                            // distances 0..32, only for NI=4
#else
#define NL 8
#endif
#define PL (1<<NI)                       // places per kind of question
#define N1 (NI*(NI-1)/2)
#define N2 ((NI+1)*NI/2)
#define N (N1*N2*8)
#define WD ((N+63)/64)
typedef uint64_t u64; typedef uint8_t u8;
#define KINDMASK ((1ull<<PL)-1)
static u64 S[N],MQ[2*PL][WD],ALLP[WD],CONSTQ; static u8 D[N][N]; static u64 (*RING)[NL][WD];
static int A1[N1][2],A2[N2][2];
static int gate(int j,int x,int k){int z[NI+1];for(int i=0;i<NI;i++)z[i]=x>>(NI-1-i)&1;
  int*a=A1[j/(N2*8)],*c=A2[j/8%N2];int p=(j&4?(z[a[0]]|z[a[1]]):(z[a[0]]&z[a[1]]))^(k==1);z[NI]=p;
  int q=(j&2?(z[c[0]]|z[c[1]]):(z[c[0]]&z[c[1]]))^(k==2);return j&1?(p|q):(p&q);}
static int moved(int*a,int*b){int n=2;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n-=a[i]==b[k];return n;}
int nworld(void){return N;}
int init(void){int n=0;for(int i=0;i<NI;i++)for(int k=i+1;k<NI;k++){A1[n][0]=i;A1[n++][1]=k;}n=0;for(int i=0;i<=NI;i++)for(int k=i+1;k<=NI;k++){A2[n][0]=i;A2[n++][1]=k;}
  if(!RING)RING=malloc(sizeof(u64)*N*NL*WD);
  memset(RING,0,sizeof(u64)*N*NL*WD);memset(MQ,0,sizeof MQ);memset(ALLP,0,sizeof ALLP);
  for(int j=0;j<N;j++){ALLP[j>>6]|=1ull<<(j&63);S[j]=0;for(int x=0;x<PL;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u64)y<<x|(u64)e<<(PL+x);}}
  for(int i=0;i<N;i++)for(int j=0;j<N;j++){
#ifdef BY_ANSWERS
    D[i][j]=__builtin_popcountll(S[i]^S[j]);
#else
    D[i][j]=moved(A1[i/(N2*8)],A1[j/(N2*8)])+moved(A2[i/8%N2],A2[j/8%N2])+__builtin_popcount((i%8)^(j%8));
#endif
    RING[i][D[i][j]][j>>6]|=1ull<<(j&63);}
  CONSTQ=0;for(int q=0;q<2*PL;q++){int c=0;for(int j=0;j<N;j++)if(S[j]>>q&1){MQ[q][j>>6]|=1ull<<(j&63);c++;}if(c==0||c==N)CONSTQ|=1ull<<q;}
  int d=0;for(int i=0;i<N;i++){int k;for(k=0;k<i;k++)if(S[k]==S[i])break;d+=k==i;}return d;}
u64 sheet(int j){return S[j];}
#ifdef HIGHTIES
#define PICK(x) (63-__builtin_clzll(x))
#else
#define PICK(x) __builtin_ctzll(x)
#endif
// HIGHTIES only changes the repair step. Search blocks and bits in the same direction.
static inline int nearest(int g, const u64 *p) {
  for (int d = 0; d < NL; d++) {
    for (int block = 0; block < WD; block++) {
#ifdef HIGHTIES
      int i = WD - 1 - block;
#else
      int i = block;
#endif
      u64 x = RING[g][d][i] & p[i];
      if (x) return i*64 + PICK(x);
    }
  }
  return -1;
}
static inline int other(int g,const u64*p,u64 m){for(int d=1;d<NL;d++)for(int i=0;i<WD;i++){u64 x=RING[g][d][i]&p[i];while(x){int h=i*64+__builtin_ctzll(x);if((S[h]^S[g])&m)return h;x&=x-1;}}return -1;}
static inline int middle(int a,int b,const u64*p){if(S[a]==S[b])return a<b?a:b;int best=-1,bk=1<<30;for(int i=0;i<WD;i++){u64 x=p[i];while(x){int h=i*64+__builtin_ctzll(x);x&=x-1;int u=D[h][a],v=D[h][b],k=(u+v)*16+abs(u-v);if(k<bk){bk=k;best=h;}}}return best;}
typedef struct{int g[2];u64 asked,pool[WD];}St;
// ops: 0 own, 1 back, 2 both. after: 0 stay, 1 the first speaker after AB reopens (record checked), 2 same without the record, 3 at hands 7 and 13 if they agree, AB or not
static inline int kindof(int ops,int t,int X){if(!ops)return X;if(t<12||ops==1)return t&1;static const int f[4]={1,0,0,1};return f[t-12];}
static inline void hand(St*s,int t,int X,int o,int may,u64 T,const u8*ord){
  (void)t;
  u64 dom=(o?KINDMASK<<PL:KINDMASK)&~s->asked,df=(S[s->g[0]]^S[s->g[1]])&~s->asked,dm=df&dom;
  if(!df&&may){int h=other(s->g[X],may==2?ALLP:s->pool,dom);if(h>=0){s->g[X]=h;dm=(S[s->g[0]]^S[s->g[1]])&dom;}}
  if(!dm){dm=dom;
#ifndef KEEPCONST
    if(dm&~CONSTQ)dm&=~CONSTQ;
#endif
  }
  int q=-1;const u8*r=ord+(X*2+o)*PL;for(int i=0;i<PL;i++)if(dm>>(r[i]+o*PL)&1){q=r[i]+o*PL;break;}
  int v=T>>q&1;s->asked|=1ull<<q;for(int i=0;i<WD;i++)s->pool[i]&=v?MQ[q][i]:~MQ[q][i];
  for(int z=0;z<2;z++)if((S[s->g[z]]>>q&1)!=(u64)v)s->g[z]=nearest(s->g[z],s->pool);}
static inline void joint(St*s){
#ifdef TAKE
  s->g[!TAKE]=s->g[TAKE];
#else
  s->g[0]=s->g[1]=middle(s->g[0],s->g[1],s->pool);
#endif
}
static u64 mix(u64 x){x+=0x9E3779B97F4A7C15ull;x=(x^x>>30)*0xBF58476D1CE4E5B9ull;x=(x^x>>27)*0x94D049BB133111EBull;return x^x>>31;}
// out: number of cases (of n) whose final answers are all right, for each condition. ord: person x kind x rank -> place
void sample(int speakers,int nc,const int*ops,const int*after,const int*ab,long n,u64 seed,const u8*ord,int nord,long*out,long*hole){
  memset(out,0,sizeof(long)*nc);memset(hole,0,sizeof(long)*nc);
  #pragma omp parallel for schedule(dynamic,256) reduction(+:out[:nc],hole[:nc])
  for(long i=0;i<n;i++){u64 a=mix(seed*1000003ull+i),b=mix(a);int w=a%N,a0=(a>>32)%N,b0=b%N;const u8*od=ord+(i%nord)*4*PL;
    for(int c=0;c<nc;c++){St s;s.g[0]=a0;s.g[1]=b0;s.asked=0;memcpy(s.pool,ALLP,sizeof ALLP);u64 T=S[w];
      for(int t=0;t<16;t++){int X=speakers>>t&1,start=t==6||t==12,k=t==12;int may=!start?0:after[c]==3?1:(after[c]&&(ab[c]>>k&1))?after[c]:0;
        hand(&s,t,X,kindof(ops[c],t,X),may,T,od);
        int e=t==5?0:t==11?1:t==15?2:-1;if(e>=0&&(ab[c]>>e&1))joint(&s);}
      out[c]+=S[s.g[0]]==T&&S[s.g[1]]==T;hole[c]+=S[s.g[0]]!=T;}}}
// every speaking order with equally many hands of A and B inside each section: 20 x 20 x 6 = 2400
static int seqs[3][20],nseq[3];
static void mkseq(void){int L[3]={6,6,4};for(int s=0;s<3;s++){nseq[s]=0;for(int m=0;m<(1<<L[s]);m++)if(__builtin_popcount(m)==L[s]/2)seqs[s][nseq[s]++]=m;}}
int order_at(int i){mkseq();int c=i%6,b=i/6%20,a=i/120;return seqs[0][a]|seqs[1][b]<<6|seqs[2][c]<<12;}
void orders(int ops,int after,int ab,long n,u64 seed,const u8*ord,int nord,long*out){mkseq();memset(out,0,sizeof(long)*2400);
  #pragma omp parallel for schedule(dynamic,64) reduction(+:out[:2400])
  for(long i=0;i<n;i++){u64 r=mix(seed*1000003ull+i),b_=mix(r);int w=r%N,a0=(r>>32)%N,b0=b_%N;const u8*od=ord+(i%nord)*4*PL;u64 T=S[w];
    for(int x=0;x<20;x++){St s1;s1.g[0]=a0;s1.g[1]=b0;s1.asked=0;memcpy(s1.pool,ALLP,sizeof ALLP);
      for(int t=0;t<6;t++){int X=seqs[0][x]>>t&1;hand(&s1,t,X,kindof(ops,t,X),0,T,od);}if(ab&1)joint(&s1);
      for(int y=0;y<20;y++){St s2=s1;for(int t=6;t<12;t++){int X=seqs[1][y]>>(t-6)&1;int may=t==6?(after==3?1:(after&&(ab&1))?after:0):0;hand(&s2,t,X,kindof(ops,t,X),may,T,od);}if(ab&2)joint(&s2);
        for(int z=0;z<6;z++){St s3=s2;for(int t=12;t<16;t++){int X=seqs[2][z]>>(t-12)&1;int may=t==12?(after==3?1:(after&&(ab&2))?after:0):0;hand(&s3,t,X,kindof(ops,t,X),may,T,od);}if(ab&4)joint(&s3);
          out[x*120+y*6+z]+=S[s3.g[0]]==T&&S[s3.g[1]]==T;}}}}}
