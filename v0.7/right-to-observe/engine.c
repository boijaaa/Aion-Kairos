// Contest for the right to observe. 480 circuits, heads and AB as in ../mutual-blindness.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
#define N 480
typedef uint64_t u64; typedef uint32_t u32; typedef uint8_t u8;
static u32 S[N],CONSTQ; static u8 D[N][N]; static u64 RING[N][8][8],MQ[32][8],ALLP[8];
static int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}},P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
static int moved(int*a,int*b){int n=2;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n-=a[i]==b[k];return n;}
void init(void){memset(RING,0,sizeof RING);memset(MQ,0,sizeof MQ);memset(ALLP,0,sizeof ALLP);
  for(int j=0;j<N;j++){ALLP[j>>6]|=1ull<<(j&63);S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}
  for(int i=0;i<N;i++)for(int j=0;j<N;j++){D[i][j]=moved(P4[i/80],P4[j/80])+moved(P5[i/8%10],P5[j/8%10])+__builtin_popcount((i%8)^(j%8));RING[i][D[i][j]][j>>6]|=1ull<<(j&63);}
  CONSTQ=0;for(int q=0;q<32;q++){int n=0;for(int j=0;j<N;j++)if(S[j]>>q&1){n++;MQ[q][j>>6]|=1ull<<(j&63);}if(!n||n==N)CONSTQ|=1u<<q;}}
u32 sheet(int j){return S[j];}
static u64 mix(u64 x){x+=0x9E3779B97F4A7C15ull;x=(x^x>>30)*0xBF58476D1CE4E5B9ull;x=(x^x>>27)*0x94D049BB133111EBull;return x^x>>31;}
static int nearest(int g,const u64*p){for(int d=0;d<8;d++)for(int i=0;i<8;i++){u64 x=RING[g][d][i]&p[i];if(x)return i*64+__builtin_ctzll(x);}return -1;}
static int other(int g,const u64*p,u32 m,int*cnt){int best=-1;*cnt=0;for(int d=1;d<8;d++)for(int i=0;i<8;i++){u64 x=RING[g][d][i]&p[i];while(x){int h=i*64+__builtin_ctzll(x);x&=x-1;if((S[h]^S[g])&m){if(best<0)best=h;++*cnt;}}}return best;}
static int middle(int a,int b,const u64*p){if(S[a]==S[b])return a<b?a:b;int best=-1,bk=1<<30;for(int i=0;i<8;i++){u64 x=p[i];while(x){int h=i*64+__builtin_ctzll(x);x&=x-1;int u=D[h][a],v=D[h][b],k=(u+v)*16+abs(u-v);if(k<bk){bk=k;best=h;}}}return best;}
typedef struct{int rule;   // bit 0 win, 1 loss, 2 both right, 3 both wrong: set = the right passes to the other person
  int priv;                // 1: an answer at a place without disagreement is known to the asker only
  int race;                // after AB: 0 fewest changes, 1 most alternatives, 2 coin, 3 the last speaker, 4 the other one
  int emerge;              // 1: AB happens when the two agree, 0: after hands 6, 12, 16
  int anykind;             // 1: both people may use both kinds of question (own kind first)
  int forced;              // -1, or 16 bits: who holds the right at each hand (then nothing is contested)
}Cfg;
typedef struct{int g[2];u32 k[2];u64 p[2][8];}St;
static void learn(St*s,int z,int q,int v){if(s->k[z]>>q&1)return;s->k[z]|=1u<<q;for(int i=0;i<8;i++)s->p[z][i]&=v?MQ[q][i]:~MQ[q][i];if((int)(S[s->g[z]]>>q&1)!=v)s->g[z]=nearest(s->g[z],s->p[z]);}
static void joint(St*s){for(int i=0;i<8;i++)s->p[0][i]=s->p[1][i]=s->p[0][i]&s->p[1][i];s->k[0]=s->k[1]=s->k[0]|s->k[1];s->g[0]=s->g[1]=middle(s->g[0],s->g[1],s->p[0]);}
typedef struct{long n,left,same[2][3],openB[2],alt[3],alt_all,out[16][4],right6[2][7][2],len[3][17],nab[8];}Acc;
static int LOG[64][8],LN;
static int run(const Cfg*c,int w,int a0,int b0,const u8*ord,u64 r,Acc*A,int log){
  u32 T=S[w];St s;s.g[0]=a0;s.g[1]=b0;s.k[0]=s.k[1]=0;memcpy(s.p[0],ALLP,64);memcpy(s.p[1],ALLP,64);
  int X=r&1,seq=0,sec=0,last=0,start=0,open=0;
  for(int t=0;t<16;t++){
    if(c->forced>=0)X=c->forced>>t&1;
    if(open){int h[2],cn[2],d[2];for(int z=0;z<2;z++){u32 kind=c->anykind?~0u:z?0xFFFF0000u:0xFFFFu;h[z]=other(s.g[z],s.p[z],kind&~s.k[z],&cn[z]);d[z]=h[z]<0?99:D[s.g[z]][h[z]];}
      int prev=X,coin=r>>(1+open)&1,tie=0,Y;
      if(c->race==0){tie=d[0]==d[1];Y=tie?coin:d[1]<d[0];}else if(c->race==1){tie=cn[0]==cn[1];Y=tie?coin:cn[1]>cn[0];}else Y=c->race==2?coin:c->race==3?prev:!prev;
      if(c->forced<0)X=Y;
      if(open<=2&&A){A->same[open-1][tie?2:X==prev?0:1]++;A->openB[open-1]+=X;}
      if(h[X]>=0)s.g[X]=h[X];
      if(log){int*L=LOG[LN++];L[0]=2;L[1]=X;L[2]=tie;L[3]=0;L[4]=0;L[5]=s.g[0];L[6]=s.g[1];L[7]=0;}
      open=0;}
    seq|=X<<t;u32 own=X?0xFFFF0000u:0xFFFFu,un=~s.k[X],df=(S[s.g[0]]^S[s.g[1]])&un,m=df&own;if(!m&&c->anykind)m=df;
    if(!m){m=own&un;if(m&~CONSTQ)m&=~CONSTQ;if(!m)m=un;}
    int q=-1;for(int pass=0;pass<2&&q<0;pass++){int kd=X^pass;const u8*o=ord+(X*2+kd)*16;for(int i=0;i<16;i++)if(m>>(o[i]+16*kd)&1){q=o[i]+16*kd;break;}}
    int v=T>>q&1,me=(int)(S[s.g[X]]>>q&1)==v,he=(int)(S[s.g[!X]]>>q&1)==v,o=me?(he?2:0):(he?1:3);
    learn(&s,X,q,v);if(!c->priv||o<2)learn(&s,!X,q,v);
    if(A)A->out[t][o]++;
    if(log){int*L=LOG[LN++];L[0]=0;L[1]=X;L[2]=q;L[3]=v;L[4]=o;L[5]=s.g[0];L[6]=s.g[1];L[7]=0;}
    if(c->rule>>o&1)X=!X;
    if(t==5&&A&&c->forced>=0){int nb=__builtin_popcount(seq&63);A->right6[0][6-nb][0]+=32-__builtin_popcount(S[s.g[0]]^T);A->right6[0][6-nb][1]++;A->right6[1][nb][0]+=32-__builtin_popcount(S[s.g[1]]^T);A->right6[1][nb][1]++;}
    int ab=c->emerge?S[s.g[0]]==S[s.g[1]]||t==15:t==5||t==11||t==15;
    if(ab){X=seq>>t&1;                    // for "same person": who spoke just before
      if(A&&sec<3)A->len[sec][t+1-start]++;
      int ok=1;for(int i=start+1;i<=t;i++)ok&=(seq>>i&1)!=(seq>>(i-1)&1);if(A&&sec<3&&!c->emerge)A->alt[sec]+=ok;if(!c->emerge)last|=ok<<sec;
      joint(&s);if(log){int*L=LOG[LN++];L[0]=1;L[1]=L[2]=L[3]=L[4]=L[7]=0;L[5]=s.g[0];L[6]=s.g[1];}
      sec++;start=t+1;open=sec;}
  }
  if(A){A->n++;A->left+=S[s.g[0]]!=T;A->alt_all+=last==7;A->nab[sec<7?sec:7]++;}
  return seq;}
void contest(const Cfg*c,long n,u64 seed,const u8*ord,int nord,Acc*out,long*hist){int nt=omp_get_max_threads();Acc*L=calloc(nt,sizeof(Acc));long*H=calloc((size_t)nt<<16,sizeof(long));
  #pragma omp parallel for schedule(static)
  for(long i=0;i<n;i++){int k=omp_get_thread_num();u64 a=mix(seed*1000003ull+i),b=mix(a),r=mix(b);H[((long)k<<16)+run(c,a%N,(a>>32)%N,b%N,ord+(i%nord)*64,r,&L[k],0)]++;}
  memset(out,0,sizeof(Acc));for(int t=0;t<nt;t++)for(size_t i=0;i<sizeof(Acc)/sizeof(long);i++)((long*)out)[i]+=((long*)&L[t])[i];
  memset(hist,0,sizeof(long)<<16);for(int t=0;t<nt;t++)for(int i=0;i<65536;i++)hist[i]+=H[((long)t<<16)+i];free(L);free(H);}
int trace(const Cfg*c,int w,int a0,int b0,const u8*ord,u64 r,int*buf){LN=0;run(c,w,a0,b0,ord,r,0,1);memcpy(buf,LOG,sizeof LOG);return LN;}
size_t accsize(void){return sizeof(Acc);}
