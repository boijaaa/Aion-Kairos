// Twelve people in a table of four groups (rows) and three places in the group (columns, = the kind of question they can ask).
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef uint64_t u64;typedef uint32_t u32;typedef uint8_t u8;
#define MAXC 2520
#define MAXW 40
#define P 12
static int NI,X,NC,WD;static u64 A[MAXC][3],MQ[3][64][MAXW],FULL[MAXW],LIVE[3];static u8 D[MAXC][MAXC];static u64 RING[MAXC][8][MAXW];static int NB[MAXC][64],NN[MAXC];
static int op(int u,int v,int o){return o?(u|v):(u&v);}
int init(int ni){NI=ni;X=1<<ni;int p1[32][2],p2[32][2],n1=0,n2=0;for(int i=0;i<ni;i++)for(int j=i+1;j<ni;j++){p1[n1][0]=i;p1[n1++][1]=j;}for(int i=0;i<=ni;i++)for(int j=i+1;j<=ni;j++){p2[n2][0]=i;p2[n2++][1]=j;}
  NC=n1*n2*8;WD=(NC+63)/64;memset(MQ,0,sizeof MQ);memset(FULL,0,sizeof FULL);memset(RING,0,sizeof RING);
  for(int c=0;c<NC;c++){int*a=p1[c/(n2*8)],*b=p2[c/8%n2],t=c%8;FULL[c>>6]|=1ull<<(c&63);
    for(int k=0;k<3;k++)A[c][k]=0;
    for(int x=0;x<X;x++){int o[3];for(int f=0;f<3;f++){int z[8];for(int i=0;i<ni;i++)z[i]=x>>(ni-1-i)&1;int p=op(z[a[0]],z[a[1]],t&4)^(f==1);z[ni]=p;o[f]=op(p,op(z[b[0]],z[b[1]],t&2)^(f==2),t&1);}
      A[c][0]|=(u64)o[0]<<x;A[c][1]|=(u64)(o[1]!=o[0])<<x;A[c][2]|=(u64)(o[2]!=o[0])<<x;}
    for(int k=0;k<3;k++)for(int x=0;x<X;x++)if(A[c][k]>>x&1)MQ[k][x][c>>6]|=1ull<<(c&63);}
  for(int k=0;k<3;k++){LIVE[k]=0;for(int x=0;x<X;x++){int n=0;for(int c=0;c<NC;c++)n+=A[c][k]>>x&1;if(n&&n<NC)LIVE[k]|=1ull<<x;}}
  for(int c=0;c<NC;c++){NN[c]=0;for(int e=0;e<NC;e++){int*a=p1[c/(n2*8)],*b=p1[e/(n2*8)],*g=p2[c/8%n2],*h=p2[e/8%n2],d=4;for(int i=0;i<2;i++)for(int j=0;j<2;j++)d-=(a[i]==b[j])+(g[i]==h[j]);d+=__builtin_popcount((c%8)^(e%8));D[c][e]=d;RING[c][d][e>>6]|=1ull<<(e&63);if(d==1)NB[c][NN[c]++]=e;}}
  return NC;}
u64 answers(int c,int k){return A[c][k];} int dist(int a,int b){return D[a][b];} int circuits(void){return NC;}
static double U(u64*r){u64 x=(*r+=0x9E3779B97F4A7C15ull);x=(x^x>>30)*0xBF58476D1CE4E5B9ull;x=(x^x>>27)*0x94D049BB133111EBull;return ((x^x>>31)>>11)*0x1p-53;}
typedef struct{int world; // 0 circuits, 1 facts that have nothing to do with one another (X per kind)
  char plan[4];           // R groups, C same place, D four from four groups with mixed places, T three from three groups with all three places, Z any four, Y any three
  int call[3];            // before the solos of a unit: 0 nothing, 1 they put together what they know and take one circuit, 2 they only move towards one circuit and share no answers
  int all;                // after each section: 0 nothing, 1 the twelve check the place where they are most split, 2 the majority wins there, unchecked
  int nall;               // how many times
  int when;               // after which sections (bits 1, 2, 4)
  int hear;               // answers reach 0 the present unit, 1 all twelve
  int count[3][P];        // solos per person and section
  int colorder[3];        // which column speaks first
  int start;              // members start this many changes away from the group's circuit; -1 = no likeness at all
  double right,odd;       // facts: chance that a group is right about a fact; chance that a member differs from the group
}Cfg;
#define CK 7
typedef struct{double n,err[CK],allwrong[CK],blind[CK],perfect[CK],heads[CK],hits[3],diffs[3],solos[3],idle[3],found,spread,blind0,rolewrong[CK][3];}Out;
typedef struct{const Cfg*c;u64 r;int w;u64 tw[3];int head[P];u64 bel[P][3],pool[P][MAXW],rec[P][3];int ord[P][64];Out*o;int*log,ln;}St;
static inline u64 ans(const St*s,int p,int k){return s->c->world?s->bel[p][k]:A[s->head[p]][k];}
static int nearest(int g,const u64*p){for(int d=0;d<8;d++)for(int i=0;i<WD;i++){u64 x=RING[g][d][i]&p[i];if(x)return i*64+__builtin_ctzll(x);}return -1;}
static void hear(St*s,int p,int k,int x,int v){if(s->rec[p][k]>>x&1)return;s->rec[p][k]|=1ull<<x;
  if(s->c->world){s->bel[p][k]=(s->bel[p][k]&~(1ull<<x))|(u64)v<<x;return;}
  for(int i=0;i<WD;i++) {
    s->pool[p][i] &= v ? MQ[k][x][i] : ~MQ[k][x][i];
  }
  if((int)(A[s->head[p]][k]>>x&1)!=v) s->head[p]=nearest(s->head[p],s->pool[p]);
}
static void note(St*s,int a,int b,int c,int d,int e){if(s->log){int*L=s->log+s->ln*(5+P);L[0]=a;L[1]=b;L[2]=c;L[3]=d;L[4]=e;for(int p=0;p<P;p++)L[5+p]=s->c->world?__builtin_popcountll(s->bel[p][0]^s->tw[0])+__builtin_popcountll(s->bel[p][1]^s->tw[1])+__builtin_popcountll(s->bel[p][2]^s->tw[2]):s->head[p];s->ln++;}}
static void solo(St*s,int sec,int me,const int*un,int n){int k=me%3;u64 mine=ans(s,me,k),df=0,open=~s->rec[me][k]&(s->c->world?(X==64?~0ull:(1ull<<X)-1):LIVE[k]);
  for(int i=0;i<n;i++) df |= mine ^ ans(s,un[i],k);
  df &= open;
  u64 m = df ? df : open;
  s->o->solos[sec]++;
  if(!m){s->o->idle[sec]++;note(s,0,me,-1,-1,-1);return;}
  int x=-1;for(int i=0;i<X;i++)if(m>>s->ord[me][i]&1){x=s->ord[me][i];break;}int v=s->tw[k]>>x&1;s->o->diffs[sec]+=df!=0;s->o->hits[sec]+=(int)(mine>>x&1)!=v;
  if(s->c->hear)for(int p=0;p<P;p++)hear(s,p,k,x,v);else for(int i=0;i<n;i++)hear(s,un[i],k,x,v);note(s,0,me,k,x,v);}
static void lean(St*s,const int*un,int n){                    // mode 2: towards the middle of the heads, each keeping to what he knows himself
  if(s->c->world){for(int k=0;k<3;k++){u64 b=0;for(int x=0;x<X;x++){int y=0;for(int i=0;i<n;i++)y+=s->bel[un[i]][k]>>x&1;b|=(u64)(2*y>n||(2*y==n&&U(&s->r)<.5))<<x;}for(int i=0;i<n;i++){int q=un[i];s->bel[q][k]=(s->bel[q][k]&s->rec[q][k])|(b&~s->rec[q][k]);}}note(s,1,un[0],n,1,0);return;}
  int best=-1,bs=1<<30;for(int c=0;c<NC;c++){int t=0,m=0;for(int i=0;i<n;i++){int d=D[s->head[un[i]]][c];t+=d;if(d>m)m=d;}t=t*16+m;if(t<bs){bs=t;best=c;}}
  for(int i=0;i<n;i++) s->head[un[i]]=nearest(best,s->pool[un[i]]);
  note(s,1,un[0],n,1,0);
}
static void call(St*s,const int*un,int n){u64 rec[3]={0};for(int i=0;i<n;i++)for(int k=0;k<3;k++)rec[k]|=s->rec[un[i]][k];
  if(s->c->world){for(int k=0;k<3;k++){u64 b=0;for(int x=0;x<X;x++){int y=0;for(int i=0;i<n;i++)y+=s->bel[un[i]][k]>>x&1;int v=rec[k]>>x&1?(int)(s->tw[k]>>x&1):2*y>n||(2*y==n&&U(&s->r)<.5);b|=(u64)v<<x;}for(int i=0;i<n;i++){s->bel[un[i]][k]=b;s->rec[un[i]][k]=rec[k];}}note(s,1,un[0],n,0,0);return;}
  u64 p[MAXW];for(int j=0;j<WD;j++){p[j]=FULL[j];for(int i=0;i<n;i++)p[j]&=s->pool[un[i]][j];}
  int best=-1,bs=1<<30;for(int j=0;j<WD;j++){u64 y=p[j];while(y){int c=j*64+__builtin_ctzll(y);y&=y-1;int t=0,m=0;for(int i=0;i<n;i++){int d=D[s->head[un[i]]][c];t+=d;if(d>m)m=d;}t=t*16+m;if(t<bs){bs=t;best=c;}}}
  for(int i=0;i<n;i++){int q=un[i];s->head[q]=best;memcpy(s->pool[q],p,WD*8);for(int k=0;k<3;k++)s->rec[q][k]=rec[k];}note(s,1,un[0],n,0,0);}
static void together(St*s){u64 used[3]={0};
  for(int t=0;t<s->c->nall;t++){int best=0,bk=-1,bx=-1,ties=0,maj=0;
    for(int k=0;k<3;k++)for(int x=0;x<X;x++){if(used[k]>>x&1)continue;int y=0;for(int p=0;p<P;p++)y+=ans(s,p,k)>>x&1;int m=y<P-y?y:P-y;if(m>best){best=m;bk=k;bx=x;ties=1;maj=2*y>P||(2*y==P&&U(&s->r)<.5);}else if(m&&m==best&&U(&s->r)*++ties<1){bk=k;bx=x;maj=2*y>P||(2*y==P&&U(&s->r)<.5);}}
    if(s->c->all==1){
      if(bk<0){for(int k=0;k<3;k++)for(int x=0;x<X;x++){int f=0;if(s->c->world||LIVE[k]>>x&1)for(int p=0;p<P;p++)f|=!(s->rec[p][k]>>x&1);if(f&&U(&s->r)*++ties<1){bk=k;bx=x;}}}
      if(bk<0){note(s,2,-1,-1,-1,-1);continue;}int v=s->tw[bk]>>bx&1;used[bk]|=1ull<<bx;for(int p=0;p<P;p++)hear(s,p,bk,bx,v);note(s,2,best,bk,bx,v);}
    else{if(bk<0){note(s,2,-1,-1,-1,-1);continue;}used[bk]|=1ull<<bx;for(int p=0;p<P;p++)if((int)(ans(s,p,bk)>>bx&1)!=maj&&!(s->rec[p][bk]>>bx&1)){
        if(s->c->world)s->bel[p][bk]^=1ull<<bx;else{u64 q[MAXW],any=0;for(int i=0;i<WD;i++){q[i]=s->pool[p][i]&(maj?MQ[bk][bx][i]:~MQ[bk][bx][i]);any|=q[i];}if(any)s->head[p]=nearest(s->head[p],q);}}
      note(s,2,best,bk,bx,maj);}}}
static void check(St*s,int ck,u64 bl[4][3]){Out*o=s->o;u64 aw[3]={~0ull,~0ull,~0ull};int e=0,pf=1,hd=0;
  for(int p=0;p<P;p++)for(int k=0;k<3;k++){u64 w=ans(s,p,k)^s->tw[k];int n=__builtin_popcountll(w);e+=n;pf&=!w;aw[k]&=w;o->rolewrong[ck][p%3]+=n/4.;}
  int a=0,b=0;for(int k=0;k<3;k++)a+=__builtin_popcountll(aw[k]);
  for(int g=0;g<4;g++)for(int k=0;k<3;k++){u64 w=~0ull;for(int i=0;i<3;i++)w&=ans(s,g*3+i,k)^s->tw[k];w&=~aw[k];b+=__builtin_popcountll(w);if(bl)bl[g][k]=w;}
  for(int p=0;p<P;p++){int d=1;for(int q=0;q<p;q++)d&=ans(s,p,0)!=ans(s,q,0)||ans(s,p,1)!=ans(s,q,1)||ans(s,p,2)!=ans(s,q,2);hd+=d;}
  o->err[ck]+=e/12.;o->allwrong[ck]+=a;o->blind[ck]+=b/4.;o->perfect[ck]+=pf;o->heads[ck]+=hd;}
static void section(St*s,int sec){const Cfg*c=s->c;int un[4][4],nu,sz;char t=c->plan[sec];int perm[P];
  if(t=='R'){nu=4;sz=3;for(int g=0;g<4;g++)for(int i=0;i<3;i++)un[g][i]=g*3+i;}
  else if(t=='C'){nu=3;sz=4;for(int u=0;u<3;u++)for(int g=0;g<4;g++)un[u][g]=g*3+c->colorder[u];}
  else if(t=='D'){nu=3;sz=4;for(;;){for(int g=0;g<4;g++){int q[3]={0,1,2};for(int i=2;i>0;i--){int j=U(&s->r)*(i+1),y=q[i];q[i]=q[j];q[j]=y;}for(int u=0;u<3;u++)un[u][g]=g*3+q[u];}int ok=1;for(int u=0;u<3;u++){int seen=0;for(int g=0;g<4;g++)seen|=1<<un[u][g]%3;ok&=seen==7;}if(ok)break;}}
  else if(t=='T'){nu=4;sz=3;for(;;){int q[3][4];for(int k=0;k<3;k++){for(int g=0;g<4;g++)q[k][g]=g;for(int i=3;i>0;i--){int j=U(&s->r)*(i+1),y=q[k][i];q[k][i]=q[k][j];q[k][j]=y;}}int ok=1;for(int u=0;u<4;u++)ok&=q[0][u]!=q[1][u]&&q[0][u]!=q[2][u]&&q[1][u]!=q[2][u];if(!ok)continue;for(int u=0;u<4;u++)for(int k=0;k<3;k++)un[u][k]=q[k][u]*3+k;break;}}
  else{sz=t=='Z'?4:3;nu=P/sz;for(int i=0;i<P;i++)perm[i]=i;for(int i=P-1;i>0;i--){int j=U(&s->r)*(i+1),y=perm[i];perm[i]=perm[j];perm[j]=y;}for(int u=0;u<nu;u++)for(int i=0;i<sz;i++)un[u][i]=perm[u*sz+i];}
  for(int u=0;u<nu;u++){if(c->call[sec]==1)call(s,un[u],sz);else if(c->call[sec]==2)lean(s,un[u],sz);for(int i=0;i<sz;i++)for(int j=0;j<c->count[sec][un[u][i]];j++)solo(s,sec,un[u][i],un[u],sz);}}
static void run(const Cfg*c,u64 seed,Out*o,int*log,int*ln){St s;memset(&s,0,sizeof s);s.c=c;s.r=seed;s.o=o;s.log=log;for(int i=0;i<3;i++)U(&s.r);o->n++;
  for(int p=0;p<P;p++){for(int i=0;i<X;i++)s.ord[p][i]=i;for(int i=X-1;i>0;i--){int j=U(&s.r)*(i+1),y=s.ord[p][i];s.ord[p][i]=s.ord[p][j];s.ord[p][j]=y;}}
  if(c->world){for(int k=0;k<3;k++)for(int x=0;x<X;x++)s.tw[k]|=(u64)(U(&s.r)<.5)<<x;
    for(int g=0;g<4;g++)for(int k=0;k<3;k++)for(int x=0;x<X;x++){int h=U(&s.r)<c->right;for(int i=0;i<3;i++){int y=h^(U(&s.r)<c->odd);s.bel[g*3+i][k]|=(u64)(y?s.tw[k]>>x&1:!(s.tw[k]>>x&1))<<x;}}}
  else{s.w=U(&s.r)*NC;for(int k=0;k<3;k++)s.tw[k]=A[s.w][k];
    for(int g=0;g<4;g++){int h=U(&s.r)*NC;for(int i=0;i<3;i++){int q=h;if(c->start<0)q=U(&s.r)*NC;for(int d=0;d<c->start;d++)q=NB[q][(int)(U(&s.r)*NN[q])];s.head[g*3+i]=q;memcpy(s.pool[g*3+i],FULL,WD*8);}}}
  note(&s,3,s.w,0,0,0);check(&s,0,0);u64 bl[4][3];
  for(int sec=0;sec<3;sec++){if(sec==2)check(&s,4,bl);
    section(&s,sec);u64 b2[4][3];check(&s,1+2*sec,b2);
    if(sec==2)for(int g=0;g<4;g++)for(int k=0;k<3;k++){u64 any=0,al=~0ull;for(int i=0;i<3;i++){u64 ok=~(ans(&s,g*3+i,k)^s.tw[k]);any|=ok;al&=ok;}o->blind0+=__builtin_popcountll(bl[g][k]);o->found+=__builtin_popcountll(bl[g][k]&any);o->spread+=__builtin_popcountll(bl[g][k]&al);}
    if(c->all && (c->when>>sec&1)) together(&s);
    if(sec!=1) check(&s,2+2*sec,0);
  }
  if(ln)*ln=s.ln;}
void sweep(const Cfg*c,long n,u64 seed,Out*out){memset(out,0,sizeof*out);
  #pragma omp parallel
  {Out o;memset(&o,0,sizeof o);
  #pragma omp for schedule(static)
  for(long i=0;i<n;i++)run(c,seed*1000003ull+i*7919ull,&o,0,0);
  #pragma omp critical
  for(size_t i=0;i<sizeof(Out)/sizeof(double);i++)((double*)out)[i]+=((double*)&o)[i];}}
int trace(const Cfg*c,u64 seed,int*log){Out o;memset(&o,0,sizeof o);int ln=0;run(c,seed,&o,log,&ln);return ln;}
int outsize(void){return sizeof(Out);} int cfgsize(void){return sizeof(Cfg);}
