// No changes to the original state transition system.
#include "engine.c"
#include <assert.h>
// For every class of truths and ordered prior pair used in the official sweep,
// return one compact row plus an optional record of representative trajectories.
#define WIDTH 16
static inline int misses(int h,u32 truth,u32 mask) {return __builtin_popcount((S[h]^truth)&mask);}
static inline int delta(int a,int b,u32 mask){return !!((S[a]^S[b])&mask);}
int run_order(const int*o,u8*rows,int size,int*examples,int randomized) {
  setord(o);
  Plan c={0};c.n=19;
  // ABABAB A BABABA B ABAB, then AB.
  const char *speaker="ABABABABABABABABAB";
  for(int t=0;t<18;t++)c.kind[t]=c.who[t]=speaker[t]=='B';
  c.what[18]=AB;
  int n=0;
  for(int k=0;k<ncls;k++)for(int p=(k*7)%121;p<N*N;p+=121){
    assert(n<size);
    int log[5*EV]={0};
    u32 y=CS[k],seen=0,probe=0;
    int a0=p/N,b0=p%N;
    run(&c,y,a0,b0,1,0,log);
    u64 fit[8];memset(fit,255,sizeof fit);fit[7]=0xffffffffULL;
    for(int t=0;t<12;t++){
      int q=log[t*5+1],v=log[t*5+2];assert(q>=0&&q<32&&!(seen>>q&1));
      seen |= 1u<<q;
      for(int i=0;i<8;i++)fit[i]&=v?MQ[q][i]:~MQ[q][i];
    }
    int a=log[58],b=log[59],m=middle(a,b,fit);
    assert(!misses(a,y,seen)&&!misses(b,y,seen)&&!misses(m,y,seen));
    // For the optional check replace only the last six probes by a shared
    // random priority list; use ordinary nearest-consistent updating.
    int ar=log[88],br=log[89],mr=log[93];
    if(randomized){ar=a;br=b;}
    for(int t=12;t<18;t++){
      int q=log[t*5+1];
      if(randomized){
        u32 allowed=((t&1)?POKE:LOOK)&~(probe|seen);
        if(allowed&~CONSTQ)allowed&=~CONSTQ;
        q=first(2,allowed);
        int v=y>>q&1;
        for(int i=0;i<8;i++)fit[i]&=v?MQ[q][i]:~MQ[q][i];
        if((S[ar]^y)>>q&1)ar=nearest(ar,fit);
        if((S[br]^y)>>q&1)br=nearest(br,fit);
        log[t*5+1]=q;log[t*5+2]=v;log[t*5+3]=ar;log[t*5+4]=br;
      }
      assert(q>=0&&q<32&&!((probe|seen)>>q&1));probe|=1u<<q;
    }
    if(randomized)mr=middle(ar,br,fit);
    assert(!misses(ar,y,seen|probe)&&!misses(br,y,seen|probe)&&!misses(mr,y,seen|probe));
    u32 held=~(seen|probe); assert(__builtin_popcount(held)==14);
    // only j=1,2 are verdict inputs; losses and delta flags never drive forecasts
    u8 r[WIDTH]={CW[k],misses(a,y,probe),misses(b,y,probe),
         misses(a,y,held),misses(b,y,held),misses(m,y,held),
         delta(a,m,held),delta(b,m,held),delta(a,b,held),
         misses(ar,y,held),misses(br,y,held),misses(mr,y,held),
         delta(ar,mr,held),delta(br,mr,held),delta(ar,br,held),__builtin_popcount((S[a]^S[b])&probe)};
    memcpy(rows+n*WIDTH,r,WIDTH);n++;
    // one example per role, stage and pass/fail pair and direction
    if(examples)for(int s=0;s<=1;s++)for(int h=0;h<=1;h++){
      int off=3+6*s,me=r[1+h]>0,peer=r[2-h]>0;
      int old=peer?r[off+h]:r[off+2],cur=me==peer?r[off+2]:r[off+(me?1-h:h)];
      if(!old==!cur)continue;
      int*e=examples+((((2*s+h)*2+me)*2+peer)*2+(cur>0))*48;
      if(e[0])continue;
      e[0]=1;e[1]=k;e[2]=a0;e[3]=b0;e[4]=a;e[5]=b;e[6]=m;e[7]=ar;e[8]=br;e[9]=mr;
      for(int t=0;t<18;t++){e[10+2*t]=log[5*t+1];e[11+2*t]=log[5*t+2];}
    }
  }
  return n;
}
