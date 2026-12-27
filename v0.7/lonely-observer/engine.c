// World lines that move. 480 circuits; one hand = one second. Heads, AB and speaking order as in Mutual Blindness.
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
#define N 480
typedef uint64_t u64; typedef uint32_t u32; typedef uint8_t u8;
static u32 S[N],CONSTQ; static u8 D[N][N]; static u64 RING[N][8][8],MQ[32][8],ALLP[8]; static int NB[N][13];
static int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}},P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
static int moved(int*a,int*b){int n=2;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n-=a[i]==b[k];return n;}
int init(void){memset(RING,0,sizeof RING);memset(MQ,0,sizeof MQ);memset(ALLP,0,sizeof ALLP);int bad=0;
  for(int j=0;j<N;j++){ALLP[j>>6]|=1ull<<(j&63);S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}
  for(int i=0;i<N;i++){int n=0;for(int j=0;j<N;j++){D[i][j]=moved(P4[i/80],P4[j/80])+moved(P5[i/8%10],P5[j/8%10])+__builtin_popcount((i%8)^(j%8));RING[i][D[i][j]][j>>6]|=1ull<<(j&63);if(D[i][j]==1&&n<13)NB[i][n++]=j;else if(D[i][j]==1)bad++;}bad+=n!=13;}
  CONSTQ=0;for(int q=0;q<32;q++){int n=0;for(int j=0;j<N;j++)if(S[j]>>q&1){n++;MQ[q][j>>6]|=1ull<<(j&63);}if(!n||n==N)CONSTQ|=1u<<q;}return bad;}
u32 sheet(int j){return S[j];}
static u64 mix(u64 x){x+=0x9E3779B97F4A7C15ull;x=(x^x>>30)*0xBF58476D1CE4E5B9ull;x=(x^x>>27)*0x94D049BB133111EBull;return x^x>>31;}
#define DRAW(r) (r=mix(r))
static int nearest(int g,const u64*p){for(int d=0;d<8;d++)for(int i=0;i<8;i++){u64 x=RING[g][d][i]&p[i];if(x)return i*64+__builtin_ctzll(x);}return -1;}
static int other(int g,const u64*p,u32 m){for(int d=1;d<8;d++)for(int i=0;i<8;i++){u64 x=RING[g][d][i]&p[i];while(x){int h=i*64+__builtin_ctzll(x);x&=x-1;if((S[h]^S[g])&m)return h;}}return -1;}
static int middle(int a,int b,const u64*p){if(S[a]==S[b])return a<b?a:b;int best=-1,bk=1<<30;for(int i=0;i<8;i++){u64 x=p[i];while(x){int h=i*64+__builtin_ctzll(x);x&=x-1;int u=D[h][a],v=D[h][b],k=(u+v)*16+abs(u-v);if(k<bk){bk=k;best=h;}}}return best;}
typedef struct{int speed;  // the world line moves after every speed-th second, 0 = never
  int move;                // 0 to a neighbour (one wire or one gate type), 1 to any of the 480
  int mem[2];              // seconds a heard answer is trusted; 0 = as far back as nothing contradicts; -1 = rewritten to fit each new world line
  int after;               // after AB: 0 stay, 1 the next speaker offers another circuit that fits what is trusted, 2 same without looking at the record, 3 like 1 but every time the two agree
  int ab;                  // 0 none, 1 meet in the middle (fits the longer memory), 2 A takes B's circuit, 3 B takes A's, 4 middle that fits the shorter memory
  int cycles,skip;         // the order is repeated; the first skip rounds are not counted
  int one;                 // 1: both start with the same circuit
  int first;               // forgotten places: 0 the one not asked for the longest time, 1 the first in the personal order
}Cfg;
static const int ORDER[16]={0,1,0,1,0,1,1,0,1,0,1,0,0,1,0,1};
typedef struct{long n;     // counted snapshots per position (19 = 16 hands + 3 AB)
  long right[2][19],none[19],onew[19],same[19],stale[19],nofit[19],heard[19],span[19],trusted[19],asked_diff[19],a_was_right[19];}Acc;
typedef struct{int q[32],v[32],t[32],n;}Rec;   // newest last
static void hear(Rec*r,int q,int v,int t){int k=0;for(int i=0;i<r->n;i++)if(r->q[i]!=q){r->q[k]=r->q[i];r->v[k]=r->v[i];r->t[k++]=r->t[i];}r->q[k]=q;r->v[k]=v;r->t[k]=t;r->n=k+1;}
static u32 trust(const Rec*r,int mem,int t,u64*p){u32 m=0;memcpy(p,ALLP,64);for(int i=r->n-1;i>=0;i--){if(mem>0&&t-r->t[i]>=mem)break;u64 x[8],any=0;for(int k=0;k<8;k++){x[k]=p[k]&(r->v[i]?MQ[r->q[i]][k]:~MQ[r->q[i]][k]);any|=x[k];}if(!any)break;memcpy(p,x,64);m|=1u<<r->q[i];}return m;}
// how many of the latest answers one world line can explain
static int span(const int*q,const int*v,int t){u64 x[8];memcpy(x,ALLP,64);int n=0;for(int i=t;i>=0&&n<256;i--,n++){u64 any=0;for(int k=0;k<8;k++){x[k]&=v[i]?MQ[q[i]][k]:~MQ[q[i]][k];any|=x[k];}if(!any)break;}return n;}
static int LOG[8192][8],LN;
static void run(const Cfg*c,u64 r,const u8*ord,Acc*A,int log){
  int w=DRAW(r)%N,g[2];g[0]=DRAW(r)%N;g[1]=DRAW(r)%N;if(c->one)g[1]=g[0];Rec R[2];R[0].n=R[1].n=0;
  u64 p[8],all[8];u32 hv=0,hm=0;memcpy(all,ALLP,64);int fits=1,ab=0,HQ[4096],HV[4096];
  for(int t=0;t<16*c->cycles;t++){int pos=t%16,X=ORDER[pos],cnt=t/16>=c->skip,sn=pos+(pos>5)+(pos>11);
    if(pos==0)ab=0;
    u32 own=X?0xFFFF0000u:0xFFFFu,tm=trust(&R[X],c->mem[X],t,p);
    if(c->after&&t&&(c->after==3||(c->ab&&(pos==0||pos==6||pos==12)))&&S[g[0]]==S[g[1]]){int h=other(g[X],c->after==2?ALLP:p,own&~tm);if(h>=0)g[X]=h;}
    u32 m=(S[g[0]]^S[g[1]])&own;int differ=m!=0;if(!m){m=own&~tm;if(m&~CONSTQ)m&=~CONSTQ;}
    int q=-1;const u8*o=ord+(X*2+X)*16;
    if(m&&!differ&&!c->first){u32 seen=0;for(int i=0;i<R[X].n;i++)seen|=1u<<R[X].q[i];
      if(m&~seen){m&=~seen;}else for(int i=0;i<R[X].n;i++)if(m>>R[X].q[i]&1){m=1u<<R[X].q[i];break;}}
    if(m){for(int i=0;i<16;i++)if(m>>(o[i]+16*X)&1){q=o[i]+16*X;break;}}
    else for(int i=0;i<R[X].n;i++)if(own>>R[X].q[i]&1){q=R[X].q[i];break;}
    int v=S[w]>>q&1;HQ[t]=q;HV[t]=v;if(A&&cnt&&differ){A->asked_diff[sn]++;A->a_was_right[sn]+=(int)(S[g[0]]>>q&1)==v;}
    for(int z=0;z<2;z++){hear(&R[z],q,v,t);if((int)(S[g[z]]>>q&1)!=v){trust(&R[z],c->mem[z],t,p);g[z]=nearest(g[z],p);}}
    if(fits){u64 any=0;for(int k=0;k<8;k++){all[k]&=v?MQ[q][k]:~MQ[q][k];any|=all[k];}fits=any!=0;}
    hm|=1u<<q;hv=(hv&~(1u<<q))|(u32)v<<q;
    #define SNAP(s) if(A&&cnt){u32 a=S[g[0]]^S[w],b=S[g[1]]^S[w];if((s)==0)A->n++;A->right[0][s]+=32-__builtin_popcount(a);A->right[1][s]+=32-__builtin_popcount(b);A->none[s]+=__builtin_popcount(a&b);A->onew[s]+=__builtin_popcount(a^b);A->same[s]+=a==b;A->stale[s]+=__builtin_popcount((hv^S[w])&hm);A->heard[s]+=__builtin_popcount(hm);A->nofit[s]+=!fits;A->span[s]+=span(HQ,HV,t);A->trusted[s]+=__builtin_popcount(trust(&R[0],c->mem[0],t,p));}
    SNAP(sn);
    if(log){int*L=LOG[LN++];L[0]=t;L[1]=w;L[2]=X;L[3]=q;L[4]=v;L[5]=g[0];L[6]=g[1];L[7]=fits;}
    if(pos==5||pos==11||pos==15){ab++;
      if(c->ab==1||c->ab==4){int z=c->mem[0]==0||(c->mem[1]>0&&c->mem[0]>c->mem[1])?0:1;if(c->ab==4)z=!z;if(c->mem[0]==c->mem[1])z=0;trust(&R[z],c->mem[z],t,p);int h=middle(g[0],g[1],p);g[0]=g[1]=h;}
      else if(c->ab==2)g[0]=g[1];else if(c->ab==3)g[1]=g[0];
      SNAP(sn+1);
      if(log){int*L=LOG[LN++];L[0]=t;L[1]=w;L[2]=-1;L[3]=L[4]=0;L[5]=g[0];L[6]=g[1];L[7]=fits;}}
    if(c->speed&&(t+1)%c->speed==0){w=c->move?(int)(DRAW(r)%N):NB[w][DRAW(r)%13];
      for(int z=0;z<2;z++)if(c->mem[z]<0){for(int i=0;i<R[z].n;i++)R[z].v[i]=S[w]>>R[z].q[i]&1;trust(&R[z],0,t,p);if(!(p[g[z]>>6]>>(g[z]&63)&1))g[z]=nearest(g[z],p);}}
  }}
void sweep(const Cfg*c,long n,u64 seed,const u8*ord,int nord,Acc*out){int nt=omp_get_max_threads();Acc*L=calloc(nt,sizeof(Acc));
  #pragma omp parallel for schedule(static)
  for(long i=0;i<n;i++)run(c,mix(seed*1000003ull+i),ord+(i%nord)*64,&L[omp_get_thread_num()],0);
  memset(out,0,sizeof(Acc));for(int t=0;t<nt;t++)for(size_t i=0;i<sizeof(Acc)/sizeof(long);i++)((long*)out)[i]+=((long*)&L[t])[i];free(L);}
int trace(const Cfg*c,u64 r,const u8*ord,int*buf){LN=0;run(c,r,ord,0,1);memcpy(buf,LOG,sizeof(int)*8*LN);return LN;}
size_t accsize(void){return sizeof(Acc);}
// two who only watch: A asks random places by looking, B by poking inside, each keeps only what they asked themselves.
// out[t][0..3] = own story holds for A, for B, for both separately, for the two put together
void watch(int speed,int move,long n,int H,u64 seed,long*out){memset(out,0,sizeof(long)*4*H);
  #pragma omp parallel
  {long*L=calloc(4*H,sizeof(long));
  #pragma omp for schedule(static)
  for(long i=0;i<n;i++){u64 r=mix(seed*1000003ull+i);int w=DRAW(r)%N;u64 a[3][8];for(int z=0;z<3;z++)memcpy(a[z],ALLP,64);
    int pl[2][16],k[2]={0,0};
    for(int t=0;t<H;t++){int X=ORDER[t%16];if(k[X]%14==0){int c=0;for(int q=0;q<16;q++)if(!(CONSTQ>>(q+16*X)&1))pl[X][c++]=q;for(int j=c-1;j>0;j--){int u=DRAW(r)%(j+1),x=pl[X][j];pl[X][j]=pl[X][u];pl[X][u]=x;}}
      int q=pl[X][k[X]++%14]+16*X,v=S[w]>>q&1,f[3];
      for(int z=0;z<3;z++){if(z==2||z==X)for(int j=0;j<8;j++)a[z][j]&=v?MQ[q][j]:~MQ[q][j];u64 any=0;for(int j=0;j<8;j++)any|=a[z][j];f[z]=any!=0;}
      L[t*4]+=f[0];L[t*4+1]+=f[1];L[t*4+2]+=f[0]&&f[1];L[t*4+3]+=f[2];
      if(speed&&(t+1)%speed==0)w=move?(int)(DRAW(r)%N):NB[w][DRAW(r)%13];}}
  #pragma omp critical
  for(int j=0;j<4*H;j++)out[j]+=L[j];
  free(L);}}
u32 constq(void){return CONSTQ;}
int neighbour(int j,int k){return NB[j][k];}
int dist(int a,int b){return D[a][b];}
// Someone who knows how the world line moves and discounts old answers accordingly. keep = how many of the latest answers are used (0 = all).
// single = 1: must answer with one world line, the one that fits the belief best.
// restrict = 1: same speaking order and same kinds of question as the pair.
static void step(const double*p,double*u){for(int j=0;j<N;j++){double s=0;for(int k=0;k<13;k++)s+=p[NB[j][k]];u[j]=s/13;}}
void ideal(int speed,int move,long n,int H,int skip,u64 seed,int keep,int restrict_,int single,double*res){double tot=0,two=0;long cnt=0;
  #pragma omp parallel for schedule(static) reduction(+:tot,two,cnt)
  for(long i=0;i<n;i++){u64 r=mix(seed*1000003ull+i);int w=DRAW(r)%N;double p[N],u[N];int Q[4096],V[4096];for(int j=0;j<N;j++)p[j]=1./N;double run=0;
    for(int t=0;t<H;t++){
      if(keep&&t>=keep){                       // rebuild the belief from the last keep-1 answers only
        for(int j=0;j<N;j++)p[j]=1./N;
        for(int s=t-keep+1;s<t;s++){double z=0;for(int j=0;j<N;j++){if((int)(S[j]>>Q[s]&1)!=V[s])p[j]=0;z+=p[j];}for(int j=0;j<N;j++)p[j]/=z;
          if(speed&&(s+1)%speed==0){if(move)for(int j=0;j<N;j++)p[j]=1./N;else{step(p,u);memcpy(p,u,sizeof p);}}}}
      u32 can=restrict_?(ORDER[t%16]?0xFFFF0000u:0xFFFFu):0xFFFFFFFFu;double pr[32]={0};
      for(int j=0;j<N;j++)if(p[j]>0)for(int q=0;q<32;q++)if(S[j]>>q&1)pr[q]+=p[j];
      int b=-1;double bs=-1;for(int q=0;q<32;q++)if(can>>q&1){double s=pr[q]<1-pr[q]?pr[q]:1-pr[q];if(s>bs+1e-12){bs=s;b=q;}}
      int v=S[w]>>b&1;Q[t]=b;V[t]=v;double z=0;for(int j=0;j<N;j++){if((int)(S[j]>>b&1)!=v)p[j]=0;z+=p[j];}for(int j=0;j<N;j++)p[j]/=z;
      if(t>=skip){int ok=0;double e[32];for(int q=0;q<32;q++){e[q]=0;for(int j=0;j<N;j++)if(S[j]>>q&1)e[q]+=p[j];}
        if(single){int bj=0;double bv=-1;for(int j=0;j<N;j++){double x=0;for(int q=0;q<32;q++)x+=S[j]>>q&1?e[q]:1-e[q];if(x>bv+1e-12){bv=x;bj=j;}}ok=32-__builtin_popcount(S[bj]^S[w]);}   // has to name one world line
        else for(int q=0;q<32;q++)ok+=(e[q]>.5)==(int)(S[w]>>q&1);
        run+=ok;}
      if(speed&&(t+1)%speed==0){if(move){w=DRAW(r)%N;for(int j=0;j<N;j++)p[j]=1./N;}else{w=NB[w][DRAW(r)%13];step(p,u);memcpy(p,u,sizeof p);}}}
    run/=H-skip;tot+=run;two+=run*run;cnt++;}
  res[0]=tot/cnt;res[1]=sqrt((two/cnt-res[0]*res[0])/cnt);}
