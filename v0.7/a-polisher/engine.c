// A offers k one-part changes of the present state, B picks one, A only says yes or no; a no rewinds to the state before the choice.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>
#define N 480
typedef uint64_t u64;typedef uint32_t u32;typedef uint8_t u8;
static u32 S[N];static int NB[N][13];static u8 WAY[N][13];
static int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}},P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
static int moved(int*a,int*b){int n=2;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n-=a[i]==b[k];return n;}
static double U(u64*r){u64 x=(*r+=0x9E3779B97F4A7C15ull);x=(x^x>>30)*0xBF58476D1CE4E5B9ull;x=(x^x>>27)*0x94D049BB133111EBull;return ((x^x>>31)>>11)*0x1p-53;}
// rules about the state itself: nothing (size 0) or 1-3 places with a wanted answer, distinct as sets of accepted states, accepting at least MINOK states
#define MINOK 24
#define MAXR 40000
static int M,SIZE[MAXR],CNT[MAXR],LIT[MAXR][3];static u8*ACC;static double PRIOR[MAXR];static u64 MASK[MAXR][8];static int FIRST[5];
static void addrule(int sz,int a,int b,int c,int*hash,int H){u64 m[8]={0};int n=0;int L[3]={a,b,c};
  for(int j=0;j<N;j++){int ok=1;for(int i=0;i<sz;i++)ok&=(int)(S[j]>>(L[i]>>1)&1)==(L[i]&1);if(ok){m[j>>6]|=1ull<<(j&63);n++;}}
  if(n<MINOK||(sz&&n==N))return;
  u64 h=1469598103934665603ull;
  for(int i=0;i<8;i++){
    h=(h^m[i])*1099511628211ull;
    h^=h>>29;
  }
  int s=h%H;
  while(hash[s]>=0){if(!memcmp(MASK[hash[s]],m,64))return;s=(s+1)%H;}hash[s]=M;memcpy(MASK[M],m,64);SIZE[M]=sz;CNT[M]=n;for(int i=0;i<3;i++)LIT[M][i]=i<sz?L[i]:-1;M++;}
int init(void){M=0;for(int j=0;j<N;j++){S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}
  for(int i=0;i<N;i++){int n=0;for(int j=0;j<N;j++){int a=moved(P4[i/80],P4[j/80]),b=moved(P5[i/8%10],P5[j/8%10]),g=(i%8)^(j%8);if(a+b+__builtin_popcount(g)==1){NB[i][n]=j;WAY[i][n++]=a?0:b?1:g==4?2:g==2?3:4;}}if(n!=13)return -1;}
  int H=200003,*hash=malloc(H*sizeof(int));for(int i=0;i<H;i++)hash[i]=-1;int lit[60],l=0;for(int q=0;q<32;q++){int n=0;for(int j=0;j<N;j++)n+=S[j]>>q&1;if(n&&n<N){lit[l++]=q*2;lit[l++]=q*2+1;}}
  FIRST[0]=0;addrule(0,0,0,0,hash,H);FIRST[1]=M;for(int a=0;a<l;a++)addrule(1,lit[a],0,0,hash,H);FIRST[2]=M;
  for(int a=0;a<l;a++)for(int b=a+1;b<l;b++)
    if((lit[a]>>1)!=(lit[b]>>1))addrule(2,lit[a],lit[b],0,hash,H);
  FIRST[3]=M;
  for(int a=0;a<l;a++)for(int b=a+1;b<l;b++){
    if((lit[a]>>1)==(lit[b]>>1))continue;
    for(int c=b+1;c<l;c++)
      if((lit[c]>>1)!=(lit[b]>>1))addrule(3,lit[a],lit[b],lit[c],hash,H);
  }
  FIRST[4]=M;
  free(hash);
  ACC=realloc(ACC,(size_t)N*M);for(int j=0;j<N;j++)for(int h=0;h<M;h++)ACC[(size_t)j*M+h]=MASK[h][j>>6]>>(j&63)&1;
  for(int h=0;h<M;h++)PRIOR[h]=.25/(FIRST[SIZE[h]+1]-FIRST[SIZE[h]]);
  return M;
}

// An OR of two distinct questions may accept exactly the same set as a dictionary rule.
static int equivalent_size(int a,int b){
  u64 accepted[8];
  for(int i=0;i<8;i++)accepted[i]=MASK[a][i]|MASK[b][i];
  for(int h=0;h<M;h++)
    if(!memcmp(accepted,MASK[h],sizeof accepted))return SIZE[h];
  return -1;
}
int info(int h,int*o){o[0]=SIZE[h];o[1]=CNT[h];for(int i=0;i<3;i++)o[2+i]=LIT[h][i];return 0;}
int first(int s){return FIRST[s];} u32 sheet(int j){return S[j];} int neighbour(int j,int k){return NB[j][k];} int way(int j,int k){return WAY[j][k];}
// rules about the way of moving: habit length 0-3 (a way used in the last n accepted moves is refused) x going back to a visited state is refused or not
static int okmoves(int w,int back,const int*ways,int nw){int m=0;for(int n=0;n<4;n++){int bad=0;for(int i=0;i<n&&i<nw;i++)bad|=ways[nw-1-i]==w;if(!bad){m|=1<<(2*n);if(!back)m|=2<<(2*n);}}return m;}
typedef struct{int k;     // options
  int pick;               // 0 random, 1 aims to be accepted, 2 asks where it is least sure, 3 in proportion to the chance of being accepted
  int keep;               // 1: refusals stay in the record, 0: rewinding wipes them (only the accepted path is left)
  int wide;               // 1: B also considers rules about the way of moving
  int leak;               // 1: B uses the promise that at least one option is acceptable
  int soft;               // 1: B allows for a wrong verdict (rate eps) instead of striking rules out
  int kind;               // A: 0 fixed rule of 1-3 places, 1 rule about the way of moving only, 2 both, 3 either of two places will do, 4 no rule at all
  int T,cap;double eps,flip;}Cfg;   // flip: how often A's verdict is the opposite of its rule
#define CP 12
static const int CHECK[CP]={0,1,2,3,5,8,12,20,30,40,100,200};
#define MAX_STEPS 200
typedef struct{
  double n,refused[CP],firsttry[MAX_STEPS],known[CP],miss[CP],wrong[CP],near[CP],left[CP];
  double stuck,empty,emptyat,back,redo,bits[2],nbits[2],changed,sizeright[CP],refhist[64],refseen;
  double or_known[4],outside,detected_outside;
  double attempted[MAX_STEPS],completed_firsttry[MAX_STEPS],reached[CP],refused_at_target;
}Out;
static const u8 PC[256]={
#define B2(n) n,n+1,n+1,n+2
#define B4(n) B2(n),B2(n+1),B2(n+1),B2(n+2)
#define B6(n) B4(n),B4(n+1),B4(n+1),B4(n+2)
B6(0),B6(1),B6(1),B6(2)};
typedef struct{int n;int*id;u8*al;double*w;double tot;float*sw;}Bel;   // hard: list of rules still possible with the way-rules still possible beside each; soft: weight per rule (and way-rule)
static void start(Bel*b,const Cfg*c){if(c->soft){int m=c->wide?8:1;for(int h=0;h<M;h++)for(int i=0;i<m;i++)b->sw[h*m+i]=PRIOR[h]/m;return;}
  b->n=M;b->tot=0;for(int h=0;h<M;h++){b->id[h]=h;b->al[h]=c->wide?255:1;b->w[h]=PRIOR[h];b->tot+=PRIOR[h]*PC[b->al[h]];}}
static double chance(const Bel*b,const Cfg*c,int j,int okm){const u8*A=ACC+(size_t)j*M;
  if(c->soft){int m=c->wide?8:1;double y=0,z=0;for(int h=0;h<M;h++)for(int i=0;i<m;i++){double w=b->sw[h*m+i];z+=w;if(A[h]&&(okm>>i&1))y+=w;}return y/z*(1-c->eps)+(1-y/z)*c->eps;}
  double y=0;for(int i=0;i<b->n;i++)if(A[b->id[i]])y+=b->w[i]*PC[b->al[i]&okm];return b->tot>0?y/b->tot:0;}
static void learn(Bel*b,const Cfg*c,int j,int okm,int v){const u8*A=ACC+(size_t)j*M;
  if(c->soft){int m=c->wide?8:1;double z=0;for(int h=0;h<M;h++)for(int i=0;i<m;i++){int y=A[h]&&(okm>>i&1);b->sw[h*m+i]*=y==v?1-c->eps:c->eps;z+=b->sw[h*m+i];}if(z<1e-20||z>1e20)for(int h=0;h<M*m;h++)b->sw[h]/=z;return;}
  int n=0;double t=0;for(int i=0;i<b->n;i++){int y=A[b->id[i]]?okm:0,a=b->al[i]&(v?y:~y);if(a){b->id[n]=b->id[i];b->w[n]=b->w[i];b->al[n]=a;t+=b->w[n]*PC[a];n++;}}b->n=n;b->tot=t;}
static void run(const Cfg*c,u64 r,Out*o,Bel*b,int*log,int*ln){
  int truth=0,tm=0,la=0,lb=0;for(int i=0;i<3;i++)U(&r);
  if(c->kind==0||c->kind==2){int s=1+(int)(U(&r)*3);truth=FIRST[s]+(int)(U(&r)*(FIRST[s+1]-FIRST[s]));}
  if(c->kind==1||c->kind==2)tm=(1+(int)(U(&r)*3))*2+1;
  int outside=0;
  if(c->kind==3){
    do{
      la=FIRST[1]+(int)(U(&r)*(FIRST[2]-FIRST[1]));
      lb=FIRST[1]+(int)(U(&r)*(FIRST[2]-FIRST[1]));
    }while((LIT[la][0]>>1)==(LIT[lb][0]>>1));
    int size=equivalent_size(la,lb);
    outside=(size<0);
    if(outside)o->outside++;
    else o->or_known[size]++;
  }
  #define OKS(j) (c->kind==3?(ACC[(size_t)(j)*M+la]|ACC[(size_t)(j)*M+lb]):ACC[(size_t)(j)*M+truth])
  int s;for(int g=0;;g++){s=U(&r)*N;if(!OKS(s))continue;int a=0;for(int i=0;i<13;i++)a+=OKS(NB[s][i]);if(a||g>5000)break;}
  int path[512],ways[512],np=1,nw=0;u8 seen[N]={0};path[0]=s;seen[s]=1;start(b,c);learn(b,c,s,255,1);o->n++;
  double ref=0;int cp=0,stuck=0,emptied=0;
  u8 firsttry[MAX_STEPS]={0};
  for(int t=0;t<=c->T;t++){
    if(cp<CP&&CHECK[cp]==t){int m=c->wide?8:1;double kn=0,mi=0,wr=0,ne=0,na=0,nr=0,sz=0,lf=0;
      if(c->soft){double z=0,y=0,q=0;for(int h=0;h<M;h++)for(int i=0;i<m;i++){double w=b->sw[h*m+i];z+=w;if(h==truth&&(c->wide?i==tm:1))y+=w;if(SIZE[h]==SIZE[truth])q+=w;}kn=c->kind!=3&&(c->wide||!tm)&&y/z>=.95;sz=q/z>=.95;}
      else{double y=0,q=0;for(int i=0;i<b->n;i++){if(b->id[i]==truth&&(b->al[i]>>tm&1))y=b->w[i];if(SIZE[b->id[i]]==SIZE[truth])q+=b->w[i]*PC[b->al[i]];lf+=PC[b->al[i]];}kn=c->kind!=3&&b->tot>0&&y/b->tot>=.95;sz=b->tot>0&&q/b->tot>=.95;}
      for(int j=0;j<N;j++){int a=OKS(j),p=chance(b,c,j,255)>.5;if(a){na++;mi+=!p;}else{nr++;wr+=p;}}
      for(int i=0;i<13;i++){int j=NB[s][i],okm=okmoves(WAY[s][i],seen[j],ways,nw);ne+=(chance(b,c,j,okm)>.5)==(OKS(j)&&(okm>>tm&1));}
      o->reached[cp]++;
      o->known[cp]+=kn;o->miss[cp]+=mi/na;o->wrong[cp]+=nr?wr/nr:0;o->near[cp]+=ne/13;o->left[cp]+=lf;o->refused[cp]+=ref;o->sizeright[cp]+=sz;cp++;}
    if(t==c->T){
      o->refused_at_target+=ref;
      for(int j=0;j<t&&j<MAX_STEPS;j++)o->completed_firsttry[j]+=firsttry[j];
      break;
    }
    int ok[13],okm[13],na;                                  // which next states would A accept?
    for(;;){na=0;for(int i=0;i<13;i++){int j=NB[s][i];okm[i]=okmoves(WAY[s][i],seen[j],ways,nw);ok[i]=OKS(j)&&(okm[i]>>tm&1);na+=ok[i];}
      if(na||np==1)break;
      np--;
      s=path[np-1];
      if(nw)nw--;
      o->back++;
    }
    int done=0,tries=0;
    while(!done){
      int opt[13],ord[13];for(int i=0;i<13;i++)ord[i]=i;
      do{for(int i=0;i<c->k;i++){int x=i+(int)(U(&r)*(13-i)),y=ord[i];ord[i]=ord[x];ord[x]=y;opt[i]=ord[i];}int g=0;for(int i=0;i<c->k;i++)g|=ok[opt[i]];if(g||!na)break;}while(1);
      int left=c->k;
      if(c->leak&&!c->soft){int n=0;double tt=0;for(int i=0;i<b->n;i++){int y=0;for(int x=0;x<c->k;x++)if(ACC[(size_t)NB[s][opt[x]]*M+b->id[i]])y|=okm[opt[x]];int a=b->al[i]&y;if(a){b->id[n]=b->id[i];b->w[n]=b->w[i];b->al[n]=a;tt+=b->w[n]*PC[a];n++;}}b->n=n;b->tot=tt;}
      while(left&&!done){
        double p[13];int q=0;
        if(c->pick)for(int i=0;i<left;i++)p[i]=chance(b,c,NB[s][opt[i]],okm[opt[i]]);
        if(!c->pick)q=U(&r)*left;
        else if(c->pick==3){double z=0;for(int i=0;i<left;i++)z+=p[i];double x=U(&r)*(z>0?z:left);for(q=0;q<left-1;q++){x-=z>0?p[q]:1;if(x<0)break;}}
        else{double best=-1;int ties=0;int sure=1;if(c->pick==2){for(int i=0;i<left;i++)if((p[i]<.5?p[i]:1-p[i])>(c->soft?c->eps+.02:1e-9))sure=0;}
          for(int i=0;i<left;i++){double v=c->pick==2&&!sure?(p[i]<.5?p[i]:1-p[i]):p[i];if(v>best+1e-9){best=v;q=i;ties=1;}else if(v>best-1e-9&&U(&r)*++ties<1)q=i;}}
        int a=opt[q],j=NB[s][a],v=ok[a];if(c->flip>0&&U(&r)<c->flip)v=!v;
        if(tries==0&&t<MAX_STEPS){
          o->attempted[t]++;
          o->firsttry[t]+=v;
          firsttry[t]=v;
        }
        tries++;
        if(log){int*L=log+*ln*8;L[0]=t;L[1]=s;L[2]=j;L[3]=v;L[4]=left;L[5]=truth;L[6]=tm;L[7]=c->soft?0:b->n;++*ln;}
        if(c->pick&&(v||c->keep)&&!c->soft){double pr=chance(b,c,j,okm[a]);pr=v?pr:1-pr;if(pr>0){o->bits[v]-=log2(pr);o->nbits[v]++;}}
        if(v||c->keep){
          learn(b,c,j,okm[a],v);
          if(!c->soft&&b->n==0){
            if(!emptied){
              emptied=1;
              o->empty++;
              o->emptyat+=t+1;
              o->detected_outside+=outside;
            }
            start(b,c);
            learn(b,c,j,okm[a],v);
            if(b->n==0)start(b,c);
          }
        }
        if(v){done=1;o->changed+=__builtin_popcount(S[s]^S[j]);ways[nw++]=WAY[s][a];s=j;path[np++]=s;seen[s]=1;}
        else{ref++;o->refseen+=seen[j];if(t<64)o->refhist[t]++;if(c->keep){opt[q]=opt[--left];}if(tries>=c->cap){stuck=1;break;}}
      }
      if(stuck)break;
      if(!done)o->redo++;
    }
    if(stuck){o->stuck++;for(;cp<CP&&CHECK[cp]<=c->T;cp++)o->refused[cp]+=ref;break;}
  }}
void sweep(const Cfg*c,long n,u64 seed,Out*out){memset(out,0,sizeof*out);
  #pragma omp parallel
  {Out o;memset(&o,0,sizeof o);Bel b;b.id=malloc(M*sizeof(int));b.al=malloc(M);b.w=malloc(M*sizeof(double));b.sw=malloc(M*8*sizeof(float));
  #pragma omp for schedule(dynamic,8)
  for(long i=0;i<n;i++)run(c,seed*1000003ull+i*7919ull,&o,&b,0,0);
  #pragma omp critical
  for(size_t i=0;i<sizeof(Out)/sizeof(double);i++)((double*)out)[i]+=((double*)&o)[i];
  free(b.id);free(b.al);free(b.w);free(b.sw);}}
int trace(const Cfg*c,u64 r,int*log){Out o;memset(&o,0,sizeof o);Bel b;b.id=malloc(M*sizeof(int));b.al=malloc(M);b.w=malloc(M*sizeof(double));b.sw=malloc(M*8*sizeof(float));int ln=0;run(c,r,&o,&b,log,&ln);free(b.id);free(b.al);free(b.w);free(b.sw);return ln;}
int outsize(void){return sizeof(Out);}

// share of starts from which the true rule can be told from all others by yes and no alone; mean number of rules that stay alike
void ceiling(long n,u64 seed,double*out){double one=0,alike=0,reach=0;
  #pragma omp parallel for reduction(+:one,alike,reach) schedule(dynamic,8)
  for(long i=0;i<n;i++){u64 r=seed*1000003ull+i*7919ull;for(int z=0;z<3;z++)U(&r);int sz=1+(int)(U(&r)*3),tr=FIRST[sz]+(int)(U(&r)*(FIRST[sz+1]-FIRST[sz])),s;
    for(;;){s=U(&r)*N;if(!ACC[(size_t)s*M+tr])continue;int a=0;for(int k=0;k<13;k++)a+=ACC[(size_t)NB[s][k]*M+tr];if(a)break;}
    u8 in[N]={0},seen[N]={0};int st[N],top=0;st[top++]=s;in[s]=seen[s]=1;while(top){int x=st[--top];for(int k=0;k<13;k++){int y=NB[x][k];seen[y]=1;if(!in[y]&&ACC[(size_t)y*M+tr]){in[y]=1;st[top++]=y;}}}
    u64 m[8]={0};int c=0;for(int j=0;j<N;j++)if(seen[j]){m[j>>6]|=1ull<<(j&63);c++;}
    int a=0;double pw=0;for(int h=0;h<M;h++){int d=0;for(int z=0;z<8&&!d;z++)d=((MASK[h][z]^MASK[tr][z])&m[z])!=0;a+=!d;if(!d)pw+=PRIOR[h];}
    one+=PRIOR[tr]/pw>=.95;alike+=a;reach+=c;}
  out[0]=one/n;out[1]=alike/n;out[2]=reach/n;}
