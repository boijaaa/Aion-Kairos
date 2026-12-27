#include <stdint.h>
#include <string.h>
#include <math.h>
#include <omp.h>
#define N 480
typedef uint64_t u64;typedef uint32_t u32;
static u32 S[N];
static int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}},P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int DIV[5]={80,8,4,2,1},MOD[5]={6,10,2,2,2};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
void init(void){for(int j=0;j<N;j++){S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}}
u32 sheet(int j){return S[j];}
static int slot(int j,int k){return j/DIV[k]%MOD[k];}
static int set(int j,int k,int v){return j+(v-slot(j,k))*DIV[k];}
static double U(u64*r){u64 x=(*r+=0x9E3779B97F4A7C15ull);x=(x^x>>30)*0xBF58476D1CE4E5B9ull;x=(x^x>>27)*0x94D049BB133111EBull;return ((x^x>>31)>>11)*0x1p-53;}
static void norm(double*p){double z=0;for(int j=0;j<N;j++)z+=p[j];for(int j=0;j<N;j++)p[j]/=z;}
// ops: string of I O M ; fill 1 = unread answers become the expected ones, 0 = admitted as unread ; lock: one part of the partner never changes
// Against the Rule: one observer who changes the partner, reads the reply and feeds the reading back into the next step.
// log (may be 0): per run, round of ending * 2 + (1 if truly at the goal); 0 if it never ended
// stop: stop once this sure. out: ended, ended&at goal, ended&not, never ended&at goal, rounds to end ; perT[t]: own estimate of right answers, truly right, belief in goal, at goal
void sweep(const char*ops,double g,double r,double pass,double think,double trust,int fill,int lock,int T,double stop,long n,u64 seed,double*out,double*perT,int*log){
  double o[6]={0};double pt[4*64]={0};
  #pragma omp parallel for reduction(+:o[:6],pt[:256]) schedule(static)
  for(long i=0;i<n;i++){u64 s=seed*1000003+i*7919;for(int k=0;k<3;k++)U(&s);
    int w=U(&s)*N,goal=U(&s)*N,lk=lock?(int)(U(&s)*5):-1;double p[N],m[N];for(int j=0;j<N;j++)p[j]=1./N;int done=0;if(log)log[i]=0;
    if(lock)for(;;){int same=0;for(int j=0;j<N;j++)same|=slot(j,lk)==slot(w,lk)&&S[j]==S[goal];if(!same)break;w=U(&s)*N;goal=U(&s)*N;lk=U(&s)*5;}       // the rule stands in the way of the goal
    for(int t=0;t<T&&!done;t++){
      for(const char*c=ops;*c;c++){
        if(*c=='I'){double b=-1;int bk=0;for(int k=0;k<5;k++){double d=0;for(int j=0;j<N;j++)if(slot(j,k)!=slot(goal,k))d+=p[j];if(d>b+1e-12){b=d;bk=k;}}
          double x=U(&s);if(bk!=lk&&x<pass)w=set(w,bk,slot(goal,bk));
          memset(m,0,sizeof m);for(int j=0;j<N;j++){m[set(j,bk,slot(goal,bk))]+=think*p[j];m[j]+=(1-think)*p[j];}memcpy(p,m,sizeof p);}
        else if(*c=='O'){double e[32]={0};for(int j=0;j<N;j++)for(int q=0;q<32;q++)if(S[j]>>q&1)e[q]+=p[j];
          double b=-1;int q=0,ties=0;for(int a=0;a<32;a++){double d=e[a]<.5?e[a]:1-e[a];if(d>b+1e-9){b=d;q=a;ties=1;}else if(d>b-1e-9&&U(&s)*++ties<1)q=a;}
          int v;if(U(&s)<r)v=S[w]>>q&1;else if(fill)v=e[q]>.5;else continue;
          for(int j=0;j<N;j++)p[j]*=(int)(S[j]>>q&1)==v?trust:1-trust;
          norm(p);}
        else{for(int j=0;j<N;j++)p[j]=p[j]>0?pow(p[j],g):0;
          norm(p);}}
      double e[32]={0};for(int j=0;j<N;j++)for(int q=0;q<32;q++)if(S[j]>>q&1)e[q]+=p[j];
      double own=0,ok=0;for(int q=0;q<32;q++){own+=e[q]>.5?e[q]:1-e[q];ok+=(e[q]>.5)==(int)(S[w]>>q&1);}
      pt[t*4]+=own;pt[t*4+1]+=ok;double pg=0;for(int j=0;j<N;j++)if(S[j]==S[goal])pg+=p[j];int at=S[w]==S[goal];pt[t*4+2]+=pg;pt[t*4+3]+=at;
      if(pg>=stop){done=1;o[0]++;o[at?1:2]++;o[4]+=t+1;if(log)log[i]=(t+1)*2+at;}}
    if(!done&&S[w]==S[goal])o[3]++;}
  for(int k=0;k<6;k++)out[k]=o[k]/n;
  for(int k=0;k<4*T;k++)perT[k]=pt[k]/n;}
