// Twelve people, the same worlds and rules as hm-atlas/engine.c, regrouped by any partition; what one regrouping keeps, loses and makes.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef uint64_t u64;typedef uint32_t u32;typedef uint8_t u8;
#define MAXC 2520
#define MAXW 40
#define P 12
#define S 10
#define T 97
static int NI,X,NC,WD;static u64 ALLX;static u64 A[MAXC][3],MQ[3][64][MAXW],FULL[MAXW],LIVE[3];static u8 D[MAXC][MAXC];static u64 RING[MAXC][8][MAXW];static int NB[MAXC][64],NN[MAXC];
static int op(int u,int v,int o){return o?(u|v):(u&v);}
int init(int ni){NI=ni;X=1<<ni;ALLX=X==64?~0ull:(1ull<<X)-1;int p1[32][2],p2[32][2],n1=0,n2=0;for(int i=0;i<ni;i++)for(int j=i+1;j<ni;j++){p1[n1][0]=i;p1[n1++][1]=j;}for(int i=0;i<=ni;i++)for(int j=i+1;j<=ni;j++){p2[n2][0]=i;p2[n2++][1]=j;}
  NC=n1*n2*8;WD=(NC+63)/64;memset(MQ,0,sizeof MQ);memset(FULL,0,sizeof FULL);memset(RING,0,sizeof RING);
  for(int c=0;c<NC;c++){int*a=p1[c/(n2*8)],*b=p2[c/8%n2],t=c%8;FULL[c>>6]|=1ull<<(c&63);
    for(int k=0;k<3;k++)A[c][k]=0;
    for(int x=0;x<X;x++){int o[3];for(int f=0;f<3;f++){int z[8];for(int i=0;i<ni;i++)z[i]=x>>(ni-1-i)&1;int p=op(z[a[0]],z[a[1]],t&4)^(f==1);z[ni]=p;o[f]=op(p,op(z[b[0]],z[b[1]],t&2)^(f==2),t&1);}
      A[c][0]|=(u64)o[0]<<x;A[c][1]|=(u64)(o[1]!=o[0])<<x;A[c][2]|=(u64)(o[2]!=o[0])<<x;}
    for(int k=0;k<3;k++)for(int x=0;x<X;x++)if(A[c][k]>>x&1)MQ[k][x][c>>6]|=1ull<<(c&63);}
  for(int k=0;k<3;k++){LIVE[k]=0;for(int x=0;x<X;x++){int n=0;for(int c=0;c<NC;c++)n+=A[c][k]>>x&1;if(n&&n<NC)LIVE[k]|=1ull<<x;}}
  for(int c=0;c<NC;c++){NN[c]=0;for(int e=0;e<NC;e++){int*a=p1[c/(n2*8)],*b=p1[e/(n2*8)],*g=p2[c/8%n2],*h=p2[e/8%n2],d=4;for(int i=0;i<2;i++)for(int j=0;j<2;j++)d-=(a[i]==b[j])+(g[i]==h[j]);d+=__builtin_popcount((c%8)^(e%8));D[c][e]=d;RING[c][d][e>>6]|=1ull<<(e&63);if(d==1)NB[c][NN[c]++]=e;}}
  return NC;}
static double U(u64*r){u64 x=(*r+=0x9E3779B97F4A7C15ull);x=(x^x>>30)*0xBF58476D1CE4E5B9ull;x=(x^x>>27)*0x94D049BB133111EBull;return ((x^x>>31)>>11)*0x1p-53;}
typedef struct{int world;  // 0 circuits, 1 facts that have nothing to do with one another (X per kind)
  int nsec,part[S][P];    // sections; which unit each person is in
  int call[S];            // before the solos of a unit: 0 nothing, 1 they put together the answers they know and take one view, 2 they share the view only
  int count[S][P];        // solos
  int hear;               // answers reach 0 the present unit, 1 all twelve
  int start;              // members start this many changes away from the group's circuit
  int mark;               // the section whose call is measured
  int checks;             // afterwards: how many of the most split places all twelve check
  int pick;               // when nobody disagrees: 0 any open place, 1 the place that best divides the circuits somebody still holds possible
  double right,odd;}Cfg;
typedef struct{double n,err[S+1],perfect[S+1],split[S+1],cat[P][5],allright,allwrong,some,gone,none,born,own,got,made,wown,wmade,blind0,found,spread,cerr[T],cperfect[T],csplit[T];}Out;
typedef struct{const Cfg*c;u64 r;int w;u64 tw[3];int head[P];u64 bel[P][3],pool[P][MAXW],rec[P][3];int ord[P][64];Out*o;int*log,ln;}St;
static inline u64 ans(const St*s,int p,int k){return s->c->world?s->bel[p][k]:A[s->head[p]][k];}
#define BITS __builtin_popcountll
static int nearest(int g,const u64*p){for(int d=0;d<8;d++)for(int i=0;i<WD;i++){u64 x=RING[g][d][i]&p[i];if(x)return i*64+__builtin_ctzll(x);}return -1;}
static void hear(St*s,int p,int k,int x,int v){if(s->rec[p][k]>>x&1)return;s->rec[p][k]|=1ull<<x;
  if(s->c->world){s->bel[p][k]=(s->bel[p][k]&~(1ull<<x))|(u64)v<<x;return;}
  for(int i=0;i<WD;i++)s->pool[p][i]&=v?MQ[k][x][i]:~MQ[k][x][i];
  if((int)(A[s->head[p]][k]>>x&1)!=v)s->head[p]=nearest(s->head[p],s->pool[p]);}
static void note(St*s,int a,int b,int c,int d,int e){if(s->log){int*L=s->log+s->ln*(5+P);L[0]=a;L[1]=b;L[2]=c;L[3]=d;L[4]=e;for(int p=0;p<P;p++)L[5+p]=s->c->world?__builtin_popcountll(s->bel[p][0]^s->tw[0])+__builtin_popcountll(s->bel[p][1]^s->tw[1])+__builtin_popcountll(s->bel[p][2]^s->tw[2]):s->head[p];s->ln++;}}
static void solo(St*s,int me,const int*un,int n){int k=me%3;u64 mine=ans(s,me,k),df=0,open=~s->rec[me][k]&(s->c->world?ALLX:LIVE[k]);
  for(int i=0;i<n;i++)df|=mine^ans(s,un[i],k);
  df&=open;u64 m=df?df:open;if(!m){note(s,0,me,-1,-1,-1);return;}
  int x=-1;for(int i=0;i<X;i++)if(m>>s->ord[me][i]&1){x=s->ord[me][i];break;}int v=s->tw[k]>>x&1;
  if(s->c->hear)for(int p=0;p<P;p++)hear(s,p,k,x,v);else for(int i=0;i<n;i++)hear(s,un[i],k,x,v);note(s,0,me,k,x,v);}
static void lean(St*s,const int*un,int n){                    // mode 2: towards the middle of the heads, each keeping to what he knows himself
  if(s->c->world){for(int k=0;k<3;k++){u64 b=0;for(int x=0;x<X;x++){int y=0;for(int i=0;i<n;i++)y+=s->bel[un[i]][k]>>x&1;b|=(u64)(2*y>n||(2*y==n&&U(&s->r)<.5))<<x;}for(int i=0;i<n;i++){int q=un[i];s->bel[q][k]=(s->bel[q][k]&s->rec[q][k])|(b&~s->rec[q][k]);}}note(s,1,un[0],n,1,0);return;}
  int best=-1,bs=1<<30;for(int c=0;c<NC;c++){int t=0,m=0;for(int i=0;i<n;i++){int d=D[s->head[un[i]]][c];t+=d;if(d>m)m=d;}t=t*16+m;if(t<bs){bs=t;best=c;}}
  for(int i=0;i<n;i++)s->head[un[i]]=nearest(best,s->pool[un[i]]);
  note(s,1,un[0],n,1,0);}
static void call(St*s,const int*un,int n){u64 rec[3]={0};for(int i=0;i<n;i++)for(int k=0;k<3;k++)rec[k]|=s->rec[un[i]][k];
  if(s->c->world){for(int k=0;k<3;k++){u64 b=0;for(int x=0;x<X;x++){int y=0;for(int i=0;i<n;i++)y+=s->bel[un[i]][k]>>x&1;int v=rec[k]>>x&1?(int)(s->tw[k]>>x&1):2*y>n||(2*y==n&&U(&s->r)<.5);b|=(u64)v<<x;}for(int i=0;i<n;i++){s->bel[un[i]][k]=b;s->rec[un[i]][k]=rec[k];}}note(s,1,un[0],n,0,0);return;}
  u64 p[MAXW];for(int j=0;j<WD;j++){p[j]=FULL[j];for(int i=0;i<n;i++)p[j]&=s->pool[un[i]][j];}
  int best=-1,bs=1<<30;for(int j=0;j<WD;j++){u64 y=p[j];while(y){int c=j*64+__builtin_ctzll(y);y&=y-1;int t=0,m=0;for(int i=0;i<n;i++){int d=D[s->head[un[i]]][c];t+=d;if(d>m)m=d;}t=t*16+m;if(t<bs){bs=t;best=c;}}}
  for(int i=0;i<n;i++){int q=un[i];s->head[q]=best;memcpy(s->pool[q],p,WD*8);for(int k=0;k<3;k++)s->rec[q][k]=rec[k];}note(s,1,un[0],n,0,0);}
static u64 sure(const St*s,int p,int k){if(s->c->world)return s->rec[p][k];u64 r=0;             // questions that p's answers settle
  for(int x=0;x<X;x++)if(LIVE[k]>>x&1){int a=0,b=0;for(int i=0;i<WD;i++){a|=(s->pool[p][i]&MQ[k][x][i])!=0;b|=(s->pool[p][i]&~MQ[k][x][i])!=0;}if(a!=b)r|=1ull<<x;}
  return r;}
static void state(St*s,int i){Out*o=s->o;int e=0,pf=1,sp=0;for(int k=0;k<3;k++)for(int p=0;p<P;p++){int n=BITS(ans(s,p,k)^s->tw[k]);e+=n;pf&=!n;}
  for(int g=0;g<4;g++)for(int k=0;k<3;k++)sp+=BITS((ans(s,g*3,k)^ans(s,g*3+1,k))|(ans(s,g*3,k)^ans(s,g*3+2,k)));
  o->err[i]+=e/12.;o->perfect[i]+=pf;o->split[i]+=sp/4.;}
static void blind(St*s,u64 bl[4][3]){for(int k=0;k<3;k++){u64 aw=~0ull;for(int p=0;p<P;p++)aw&=ans(s,p,k)^s->tw[k];for(int g=0;g<4;g++){u64 w=~aw;for(int i=0;i<3;i++)w&=ans(s,g*3+i,k)^s->tw[k];bl[g][k]=w;}}}
static void section(St*s,int sec){const Cfg*c=s->c;int un[P][P],sz[P]={0},mk=sec==c->mark;Out*o=s->o;u64 rb[P][3],ra[P][3],kb[P][3],za[P][3];
  for(int p=0;p<P;p++){int u=c->part[sec][p];un[u][sz[u]++]=p;}
  if(mk)for(int p=0;p<P;p++)for(int k=0;k<3;k++){rb[p][k]=~(ans(s,p,k)^s->tw[k])&ALLX;kb[p][k]=sure(s,p,k);}
  for(int u=0;u<P;u++)if(sz[u]){int n=sz[u];if(c->call[sec]==1)call(s,un[u],n);else if(c->call[sec]==2)lean(s,un[u],n);
    if(mk)for(int k=0;k<3;k++){u64 any=0,al=ALLX,kn=0;for(int i=0;i<n;i++){any|=rb[un[u][i]][k];al&=rb[un[u][i]][k];kn|=kb[un[u][i]][k];}
      for(int i=0;i<n;i++){int p=un[u][i];u64 b=rb[p][k],a=ra[p][k]=~(ans(s,p,k)^s->tw[k])&ALLX,z=za[p][k]=sure(s,p,k);
        o->cat[p][0]+=BITS(b&a);o->cat[p][1]+=BITS(b&~a);o->cat[p][2]+=BITS(~b&a&any);o->cat[p][3]+=BITS(a&~any);o->cat[p][4]+=BITS(ALLX&~b&~a);
        o->allright+=BITS(al&~a)/12.;o->allwrong+=BITS(ALLX&~any)/12.;o->own+=BITS(kb[p][k])/12.;o->got+=BITS(z&kn&~kb[p][k])/12.;o->made+=BITS(z&~kn)/12.;}}
    for(int i=0;i<n;i++)for(int j=0;j<c->count[sec][un[u][i]];j++)solo(s,un[u][i],un[u],n);}
  if(mk)for(int k=0;k<3;k++){u64 b=0,a=0,y=0,z=0;for(int p=0;p<P;p++){b|=rb[p][k];a|=ra[p][k];y|=kb[p][k];z|=za[p][k];}o->wown+=BITS(y);o->wmade+=BITS(z&~y);o->some+=BITS(b);o->gone+=BITS(b&~a);o->none+=BITS(ALLX&~b);o->born+=BITS(a&~b);}}
static void tally(St*s,int t){Out*o=s->o;int e=0,pf=1,sp=0;for(int k=0;k<3;k++){u64 d=0;for(int p=0;p<P;p++){int n=BITS(ans(s,p,k)^s->tw[k]);e+=n;pf&=!n;d|=ans(s,p,k)^ans(s,0,k);}sp+=BITS(d);}o->cerr[t]+=e/12.;o->cperfect[t]+=pf;o->csplit[t]+=sp;}
static void checks(St*s){u64 used[3]={0};tally(s,0);
  for(int t=1;t<=s->c->checks;t++){int best=0,bk=-1,bx=-1,ties=0;
    for(int k=0;k<3;k++)for(int x=0;x<X;x++){if(used[k]>>x&1)continue;int y=0;for(int p=0;p<P;p++)y+=ans(s,p,k)>>x&1;int m=y<P-y?y:P-y;if(m>best){best=m;bk=k;bx=x;ties=1;}else if(m&&m==best&&U(&s->r)*++ties<1){bk=k;bx=x;}}
    if(bk<0&&s->c->pick&&!s->c->world){double bs=0;ties=0;for(int k=0;k<3;k++)for(int x=0;x<X;x++)if(LIVE[k]>>x&1){double v=0;int f=0;
        for(int p=0;p<P;p++){int a=0,n=0;for(int i=0;i<WD;i++){a+=BITS(s->pool[p][i]&MQ[k][x][i]);n+=BITS(s->pool[p][i]);}double w=(double)(a<n-a?a:n-a)/n;if(w>v)v=w;f|=!(s->rec[p][k]>>x&1);}
        if(f&&v>bs){bs=v;bk=k;bx=x;ties=1;}else if(f&&v>0&&v==bs&&U(&s->r)*++ties<1){bk=k;bx=x;}}if(bk<0)ties=0;}
    if(bk<0)for(int k=0;k<3;k++)for(int x=0;x<X;x++){int f=0;if(s->c->world||LIVE[k]>>x&1)for(int p=0;p<P;p++)f|=!(s->rec[p][k]>>x&1);if(f&&U(&s->r)*++ties<1){bk=k;bx=x;}}
    if(bk<0){note(s,2,-1,-1,-1,-1);tally(s,t);continue;}
    int v=s->tw[bk]>>bx&1;used[bk]|=1ull<<bx;for(int p=0;p<P;p++)hear(s,p,bk,bx,v);note(s,2,best,bk,bx,v);tally(s,t);}}
static void run(const Cfg*c,u64 seed,Out*o,int*log,int*ln){St s;memset(&s,0,sizeof s);s.c=c;s.r=seed;s.o=o;s.log=log;for(int i=0;i<3;i++)U(&s.r);o->n++;
  for(int p=0;p<P;p++){for(int i=0;i<X;i++)s.ord[p][i]=i;for(int i=X-1;i>0;i--){int j=U(&s.r)*(i+1),y=s.ord[p][i];s.ord[p][i]=s.ord[p][j];s.ord[p][j]=y;}}
  if(c->world){for(int k=0;k<3;k++)for(int x=0;x<X;x++)s.tw[k]|=(u64)(U(&s.r)<.5)<<x;
    for(int g=0;g<4;g++)for(int k=0;k<3;k++)for(int x=0;x<X;x++){int h=U(&s.r)<c->right;for(int i=0;i<3;i++){int y=h^(U(&s.r)<c->odd);s.bel[g*3+i][k]|=(u64)(y?s.tw[k]>>x&1:!(s.tw[k]>>x&1))<<x;}}}
  else{s.w=U(&s.r)*NC;for(int k=0;k<3;k++)s.tw[k]=A[s.w][k];
    for(int g=0;g<4;g++){int h=U(&s.r)*NC;for(int i=0;i<3;i++){int q=h;for(int d=0;d<c->start;d++)q=NB[q][(int)(U(&s.r)*NN[q])];s.head[g*3+i]=q;memcpy(s.pool[g*3+i],FULL,WD*8);}}}
  note(&s,3,s.w,0,0,0);state(&s,0);u64 bl[4][3];
  for(int i=0;i<c->nsec;i++){if(i==c->nsec-1)blind(&s,bl);section(&s,i);state(&s,i+1);}
  for(int g=0;g<4;g++)for(int k=0;k<3;k++){u64 any=0,al=~0ull;for(int i=0;i<3;i++){u64 ok=~(ans(&s,g*3+i,k)^s.tw[k]);any|=ok;al&=ok;}o->blind0+=BITS(bl[g][k]);o->found+=BITS(bl[g][k]&any);o->spread+=BITS(bl[g][k]&al);}
  checks(&s);if(ln)*ln=s.ln;}
void sweep(const Cfg*c,long n,u64 seed,Out*out){memset(out,0,sizeof*out);
  #pragma omp parallel
  {Out o;memset(&o,0,sizeof o);
  #pragma omp for schedule(static)
  for(long i=0;i<n;i++)run(c,seed*1000003ull+i*7919ull,&o,0,0);
  #pragma omp critical
  for(size_t i=0;i<sizeof(Out)/sizeof(double);i++)((double*)out)[i]+=((double*)&o)[i];}}
int trace(const Cfg*c,u64 seed,Out*o,int*log){memset(o,0,sizeof*o);int ln=0;run(c,seed,o,log,&ln);return ln;}
int outsize(void){return sizeof(Out);} int cfgsize(void){return sizeof(Cfg);}
