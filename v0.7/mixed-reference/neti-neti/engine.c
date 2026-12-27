// Neti Neti: five proposals are rejected, then all 480 circuits of v0.6 are searched. A reason ("this one of the 32 answers is different")
// can be given for the proposals, for what the search finds, for both or for neither.
#include <omp.h>
#include <stdint.h>
#include <string.h>
#define N 480
#define WAYS 14            // 0 search with reasons; 1 search without; then alike, any, scattered for: 2-4 reasons for both; 5-7 for neither; 8-10 proposals forgotten; 11-13 for the proposals only
#define LAST 40            // looks followed one by one
typedef uint32_t u32; typedef uint64_t u64;
static u32 S[N]; static uint8_t D[N][N];
static const int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}}, P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;
  const int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
void init(void){
  for(int j=0;j<N;j++){S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}
  for(int i=0;i<N;i++)for(int j=0;j<N;j++)D[i][j]=(uint8_t)__builtin_popcount(S[i]^S[j]);}
u32 sheet(int j){return S[j];}
static u64 next(u64*r){u64 z=(*r+=0x9E3779B97F4A7C15ull);z=(z^(z>>30))*0xBF58476D1CE4E5B9ull;z=(z^(z>>27))*0x94D049BB133111EBull;return z^(z>>31);}
static int lot(u64*r,int n){return (int)(((next(r)>>32)*(u64)n)>>32);}
// the pool in order of how few answers differ from circuit c, ties by lot
static void nearest(u64*r,int c,const int*pool,int n,int*out){u64 k[N];
  for(int i=0;i<n;i++){out[i]=pool[i];k[i]=((u64)D[c][pool[i]]<<32)|(next(r)>>32);}
  for(int i=1;i<n;i++){u64 key=k[i];int o=out[i],j=i-1;while(j>=0&&k[j]>key){k[j+1]=k[j];out[j+1]=out[j];j--;}k[j+1]=key;out[j+1]=o;}}
static int known(const int*P,int m,int c){for(int j=0;j<m;j++)if(S[P[j]]==S[c])return 1;return 0;}
// five proposals with different answers, out of the 240: 0 alike, 1 any, 2 scattered
static void propose(u64*r,int kind,const int*L,int*P){int m=0;
  P[m++]=L[lot(r,240)];
  if(kind==0){int o[N];nearest(r,P[0],L,240,o);for(int i=0;i<240&&m<5;i++)if(!known(P,m,o[i]))P[m++]=o[i];}
  else if(kind==1){while(m<5){int a=L[lot(r,240)];if(!known(P,m,a))P[m++]=a;}}
  else while(m<5){int best=-1,at=0,ties=0;
    for(int i=0;i<240;i++){int d=99;for(int j=0;j<m;j++)if(D[P[j]][L[i]]<d)d=D[P[j]][L[i]];
      if(d>best){best=d;at=L[i];ties=1;}else if(d==best&&lot(r,++ties)==0)at=L[i];}
    P[m++]=at;}
  for(int i=4;i>0;i--){int j=lot(r,i+1),t=P[i];P[i]=P[j];P[j]=t;}}
static u32 reason(u64*r,u32 x){int k=lot(r,__builtin_popcount(x));while(k--)x&=x-1;return x&-x;}
// keep what agrees with the target in the place that was said, and drop everything with the same answers as the one just seen
static int keep(int16_t*left,int n,u32 place,u32 target,u32 seen){int m=0;for(int i=0;i<n;i++){u32 v=S[left[i]];left[m]=left[i];m+=((v^target)&place)==0&&v!=seen;}return m;}
// number of looks until the target. P: proposals or 0. forget: the proposals are looked at, and nothing is kept of them
static int looks(u64*r,int t,const int*P,int forget,int for_proposals,int for_found){
  int16_t left[N];int n=N,k=0;u32 T=S[t];for(int i=0;i<N;i++)left[i]=(int16_t)i;
  if(P)for(int i=0;i<5;i++){k++;if(S[P[i]]==T)return k;if(!forget)n=keep(left,n,for_proposals?reason(r,S[P[i]]^T):0,T,S[P[i]]);}
  for(;;){int c=left[lot(r,n)];k++;if(S[c]==T)return k;n=keep(left,n,for_found?reason(r,S[c]^T):0,T,S[c]);}}
typedef struct{long n,sum,by[LAST+1];}Stat;           // by[k]: found at look k
static void add(Stat*s,int k){s->n++;s->sum+=k;if(k<=LAST)s->by[k]++;}
// every centre of the 240 with every target, once. out[way][0 inside the 240, 1 outside]; the sums are whole numbers, so threads do not matter
void batch(u64 seed,Stat out[WAYS][2]){memset(out,0,sizeof(Stat)*WAYS*2);
  #pragma omp parallel
  {Stat a[WAYS][2];memset(a,0,sizeof a);int all[N];for(int i=0;i<N;i++)all[i]=i;
  #pragma omp for schedule(dynamic,4)
  for(int c=0;c<N;c++){u64 r=seed*1000003ull+(u64)c*7919ull;next(&r);int L[N];nearest(&r,c,all,N,L);
    for(int t=0;t<N;t++){int o=!known(L,240,t);
      add(&a[0][o],looks(&r,t,0,0,0,1));add(&a[1][o],looks(&r,t,0,0,0,0));
      for(int k=0;k<3;k++){int P[5];propose(&r,k,L,P);
        add(&a[2+k][o],looks(&r,t,P,0,1,1));add(&a[5+k][o],looks(&r,t,P,0,0,0));add(&a[8+k][o],looks(&r,t,P,1,0,1));add(&a[11+k][o],looks(&r,t,P,0,1,0));}}}
  #pragma omp critical
  for(int i=0;i<WAYS;i++)for(int o=0;o<2;o++){out[i][o].n+=a[i][o].n;out[i][o].sum+=a[i][o].sum;for(int k=0;k<=LAST;k++)out[i][o].by[k]+=a[i][o].by[k];}}}
int statsize(void){return (int)sizeof(Stat);}
