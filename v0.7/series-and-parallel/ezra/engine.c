// EzRa: two people and the 480 circuits of Aion-Kairos, each with names of their own for the four wires and maybe reading 0 and 1 the other way round.
// The turns and the rules are those of ../natural-agreement/engine.c. What is new is that whatever the other person says has to be translated.
#include <omp.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define N 480                       // circuits
#define M 48                        // dictionaries: 24 ways to name four wires, times 2 ways to read 0 and 1
#define EV 40                       // steps in a run, at most
#define PAIRS 400                   // pairs of looking orders
#define LOOK 0x0000FFFFu            // questions 0-15: what comes out (A asks these)
#define POKE 0xFFFF0000u            // questions 16-31: can an inner change flip it (B asks these)
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int64_t i64;
static u32 S[N], CONSTQ;                                                    // the 32 answers of every circuit; questions with one answer for all circuits
static u8 EDIT[N][N], INV[M], FAR[M][M], NEAR[M][M], ASKED[M][32], LOOKS[PAIRS][2][32];
static u16 RENAME[M][N];                                                    // the same circuit in the other person's names
static int NAME[M/2][4];
static const int P4[6][2]={{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}}, P5[10][2]={{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
static int op(int u,int v,int o){return o?(u|v):(u&v);}
static int gate(int j,int x,int k){int z[5];for(int i=0;i<4;i++)z[i]=x>>(3-i)&1;
  const int*a=P4[j/80],*c=P5[j/8%10];int p=op(z[a[0]],z[a[1]],j&4)^(k==1);z[4]=p;return op(p,op(z[c[0]],z[c[1]],j&2)^(k==2),j&1);}
static int common(const int*a,const int*b){int n=0;for(int i=0;i<2;i++)for(int k=0;k<2;k++)n+=a[i]==b[k];return n;}
static int find(const int(*t)[2],int n,int a,int b){for(int i=0;i<n;i++)if((t[i][0]==a&&t[i][1]==b)||(t[i][0]==b&&t[i][1]==a))return i;return -1;}
void init(void){
  CONSTQ=0;
  for(int j=0;j<N;j++){S[j]=0;for(int x=0;x<16;x++){int y=gate(j,x,0),e=(y^gate(j,x,1))|(y^gate(j,x,2));S[j]|=(u32)y<<x|(u32)e<<(16+x);}}
  for(int i=0;i<N;i++)for(int j=0;j<N;j++)EDIT[i][j]=(u8)(4-common(P4[i/80],P4[j/80])-common(P5[i/8%10],P5[j/8%10])+__builtin_popcount((unsigned)((i%8)^(j%8))));
  for(int q=0;q<32;q++){int n=0;for(int j=0;j<N;j++)n+=S[j]>>q&1;if(n==0||n==N)CONSTQ|=1u<<q;}
  int n=0;
  for(int a=0;a<4;a++)for(int b=0;b<4;b++)for(int c=0;c<4;c++)for(int d=0;d<4;d++)if(a!=b&&a!=c&&a!=d&&b!=c&&b!=d&&c!=d){int t[4]={a,b,c,d};memcpy(NAME[n++],t,sizeof t);}
  for(int g=0;g<M;g++){                                                     // dictionary g = 2 * naming + flip: wire i is called NAME[i] by the other
    const int*p=NAME[g/2];int flip=g&1;
    for(int j=0;j<N;j++){const int*a=P4[j/80],*c=P5[j/8%10];int c0=c[0]<4?p[c[0]]:4,c1=c[1]<4?p[c[1]]:4;
      RENAME[g][j]=(u16)(find(P4,6,p[a[0]],p[a[1]])*80+find(P5,10,c0,c1)*8+((j%8)^(flip?7:0)));}
    for(int x=0;x<16;x++){int y=0;for(int i=0;i<4;i++)if((x>>(3-i)&1)^flip)y|=1<<(3-p[i]);ASKED[g][x]=(u8)y;ASKED[g][16+x]=(u8)(16+y);}
    for(int h=0;h<M;h++){int d=(g&1)!=(h&1),back=(g&1)==(h&1);for(int i=0;i<4;i++){d+=p[i]!=NAME[h/2][i];back&=NAME[h/2][p[i]]==i;}FAR[g][h]=(u8)d;if(back)INV[g]=(u8)h;}}
  for(int g=0;g<M;g++){int k=0;for(int d=0;d<6;d++)for(int h=0;h<M;h++)if(FAR[g][h]==d)NEAR[g][k++]=(u8)h;}}
void setlooks(const int*o){for(int i=0;i<PAIRS;i++)for(int p=0;p<2;p++)for(int r=0;r<32;r++)LOOKS[i][p][r]=(u8)o[(i*2+p)*32+r];}
void tables(u32*s,u16*rename){memcpy(s,S,sizeof S);memcpy(rename,RENAME,sizeof RENAME);}
typedef struct{
  int middle,reopen;                // brought into line in the middle: 0 nothing, 1 the names, 2 names and answers. Another circuit: 0 never, 1 if they agree by themselves, 2 always
  int known,different;              // both know the names are the same; the true dictionary is any of the 48
  int price,start,ties;             // cost of one changed name; first dictionaries at random; ties go to larger numbers
  int hands[3],together,choose;     // hands in each part; middle questions seen by both at once (bit 0 first, bit 1 second); at places that tell the dictionaries apart best
}Setting;
typedef struct{u64 n,different,wrong,wrong_different,before,before_different,off_n[6],off_wrong[6],pair_n[PAIRS],pair_wrong[PAIRS],answers[EV],names[EV],
  agree[2],agree_off[2],reopened[2],names_changed,circuits_changed,left_n[M+1],left_wrong[M+1];}Count;
// head: own circuit in own names. dict: how the other's names turn into own names. asked, value: what each asked, in the asker's names.
// fits: circuits that agree with what this person asked. open: A-to-B dictionaries that agree with the places both looked at.
typedef struct{const Setting*c;int head[2],dict[2];u32 asked[2],value[2];u8 fits[2][N];u16 list[2][N];int len[2];u64 open;}State;
static inline int opened(const State*s,int x,int g){return (int)(s->open>>(x?g:INV[g])&1);}
static inline int holds(const State*s,int x,int h,int g){return opened(s,x,g)&&s->fits[x][h]&&s->fits[!x][RENAME[INV[g]][h]];}
static void hear(State*s,int x,int q,int v){s->asked[x]|=1u<<q;s->value[x]|=(u32)v<<q;int n=0;
  for(int j=0;j<N;j++){if((int)(S[j]>>q&1)!=v)s->fits[x][j]=0;if(s->fits[x][j])s->list[x][n++]=(u16)j;}
  s->len[x]=n;}
static inline int rank(int ties,int size,int k){return ties?size-1-k:k;}
// the nearest circuit and dictionary that fit everything heard. need: must answer one of these questions differently. fixed: keep this dictionary (-1: any)
static int nearest(const State*s,int x,u32 need,int fixed,int*head,int*dict){
  int h0=s->head[x],g0=s->dict[x],price=s->c->price,ties=s->c->ties;i64 best=INT64_MAX;
  for(int k=0;k<M;k++){int g=fixed>=0?fixed:NEAR[g0][k],d=fixed>=0?0:FAR[g0][g];
    if(fixed>=0&&k)break;
    if((s->c->known&&g)||!opened(s,x,g))continue;
    if(((i64)(price*d)<<40)>best)break;
    const u16*other=RENAME[INV[g]];
    for(int i=0;i<s->len[x];i++){int h=s->list[x][i];if(!s->fits[!x][other[h]]||(need&&!((S[h]^S[h0])&need)))continue;
      i64 key=((i64)(price*d+EDIT[h0][h])<<40)|((i64)d<<32)|((i64)rank(ties,N,h)<<8)|rank(ties,M,g);if(key<best){best=key;*head=h;*dict=g;}}}
  return best<INT64_MAX;}
// one circuit and one dictionary for both: the fewest changes in all, then the most even split
static void joint(const State*s,int*circuit,int*dictionary){
  int a=s->head[0],b=s->head[1],ga=s->dict[0],gb=s->dict[1],price=s->c->price,ties=s->c->ties;i64 best=INT64_MAX;
  if(ga==INV[gb]&&S[a]==S[RENAME[ga][b]]){int c=RENAME[ga][b];*circuit=rank(ties,N,a)<rank(ties,N,c)?a:c;*dictionary=gb;return;}
  for(int g=0;g<M;g++){if((s->c->known&&g)||!(s->open>>g&1))continue;int da=FAR[ga][INV[g]],db=FAR[gb][g];
    for(int i=0;i<s->len[0];i++){int c=s->list[0][i],e=RENAME[g][c];if(!s->fits[1][e])continue;int u=EDIT[a][c]+price*da,v=EDIT[b][e]+price*db;
      i64 key=((i64)(u+v)<<48)|((i64)abs(u-v)<<40)|((i64)(da+db)<<32)|((i64)rank(ties,N,c)<<8)|rank(ties,M,g);if(key<best){best=key;*circuit=c;*dictionary=g;}}}}
static void settle(State*s,int answers){int c=0,g=0;joint(s,&c,&g);s->dict[0]=INV[g];s->dict[1]=g;
  if(answers){s->head[0]=c;s->head[1]=RENAME[g][c];}
  else for(int z=0;z<2;z++)if(!holds(s,z,s->head[z],s->dict[z])){int h=0,d=0;nearest(s,z,0,s->dict[z],&h,&d);s->head[z]=h;}}
static inline int first(const u8*order,u32 m){for(int r=0;r<32;r++)if(m>>order[r]&1)return order[r];return -1;}
static u32 telling(const State*s,int x,u32 from){                           // the places that leave the fewest dictionaries, on average
  i64 low=INT64_MAX;u32 out=0;
  for(int q=0;q<32;q++)if(from>>q&1){int n[32]={0};i64 sum=0;for(int g=0;g<M;g++)if(s->open>>g&1)n[ASKED[x?INV[g]:g][q]]++;
    for(int r=0;r<32;r++)sum+=(i64)n[r]*n[r];
    if(sum<low){low=sum;out=0;}
    if(sum==low)out|=1u<<q;}
  return out;}
static void note(const State*s,const int*truth,int step,Count*t){if(!t)return;
  t->answers[step]+=(u64)(__builtin_popcount(S[s->head[0]]^S[truth[0]])+__builtin_popcount(S[s->head[1]]^S[truth[1]]));
  t->names[step]+=(u64)((S[RENAME[s->dict[0]][truth[1]]]==S[truth[0]])+(S[RENAME[s->dict[1]][truth[0]]]==S[truth[1]]));}
static void line(const State*s,int**log,int why,int q,int v){if(*log){int r[7]={why,q,v,s->head[0],s->head[1],s->dict[0],s->dict[1]};memcpy(*log,r,sizeof r);*log+=7;}}
static int astray(const State*s,const int*truth){return S[s->head[0]]!=S[truth[0]]||S[s->head[1]]!=S[truth[1]];}
// why: 0 the answers differ, 1 another circuit was taken, 2 out of habit, 3 + middle brought into line, 5 last joint answer, 6 chosen place
static void run(const Setting*c,int w,int a0,int b0,int sigma,int ga,int gb,int pair,Count*t,int*log){
  State s={.c=c,.head={a0,b0},.dict={ga,gb},.open=(1ull<<M)-1};int truth[2]={w,RENAME[sigma][w]},step=0;
  for(int x=0;x<2;x++){memset(s.fits[x],1,N);for(int j=0;j<N;j++)s.list[x][j]=(u16)j;s.len[x]=N;}
  note(&s,truth,step++,t);
  for(int part=0;part<3;part++){int hands=c->hands[part],n=hands+(part<2);
    for(int i=0;i<n;i++){
      int x=i<hands?((i&1)^(part==1)):part,why=0,both=part<2&&i==hands&&(c->together>>part&1);        // the question in the middle: first A, then B
      u32 mine=(x?POKE:LOOK)&~s.asked[x],said=S[RENAME[s.dict[x]][s.head[!x]]];
      if(part&&i==0){int same=S[s.head[x]]==said,h=0,g=0;
        if(t){t->agree[part-1]+=(u64)same;t->agree_off[part-1]+=(u64)(same&&S[RENAME[s.dict[x]][truth[!x]]]!=S[truth[x]]);}
        if((c->reopen==2||(c->reopen==1&&same))&&nearest(&s,x,mine,-1,&h,&g)){s.head[x]=h;s.dict[x]=g;why=1;said=S[RENAME[g][s.head[!x]]];if(t)t->reopened[part-1]++;}}
      u32 m=(S[s.head[x]]^said)&mine;
      if(!m){why=2;m=mine;if(m&~CONSTQ)m&=~CONSTQ;}
      if(both&&c->choose){m=telling(&s,x,mine);why=6;}
      int q=first(LOOKS[pair][x],m),v=(int)(S[truth[x]]>>q&1);hear(&s,x,q,v);
      if(both){int r=ASKED[x?INV[sigma]:sigma][q],forA=x?r:q,forB=x?q:r;hear(&s,!x,r,(int)(S[truth[!x]]>>r&1));for(int g=0;g<M;g++)if(ASKED[g][forA]!=forB)s.open&=~(1ull<<g);}
      for(int z=0;z<2;z++)if(!holds(&s,z,s.head[z],s.dict[z])){int h=0,g=0;nearest(&s,z,0,-1,&h,&g);if(t){t->names_changed+=g!=s.dict[z];t->circuits_changed+=h!=s.head[z];}s.head[z]=h;s.dict[z]=g;}
      note(&s,truth,step++,t);line(&s,&log,why,q,v);}
    if(part<2){if(c->middle){settle(&s,c->middle==2);line(&s,&log,3+c->middle,-1,-1);}note(&s,truth,step++,t);}}
  int before=astray(&s,truth);settle(&s,1);note(&s,truth,step,t);line(&s,&log,5,-1,-1);
  if(t){int e=astray(&s,truth),off=FAR[0][sigma],left=__builtin_popcountll(s.open);t->n++;t->wrong+=(u64)e;t->before+=(u64)before;t->off_n[off]++;t->off_wrong[off]+=(u64)e;
    if(sigma||!c->different){t->different++;t->wrong_different+=(u64)e;t->before_different+=(u64)before;t->pair_n[pair]++;t->pair_wrong[pair]+=(u64)e;t->left_n[left]++;t->left_wrong[left]+=(u64)e;}}}
static inline u64 mix(u64*x){u64 z=(*x+=0x9E3779B97F4A7C15ull);z=(z^(z>>30))*0xBF58476D1CE4E5B9ull;z=(z^(z>>27))*0x94D049BB133111EBull;return z^(z>>31);}
// runs from, ..., to - 1 of a seed: true circuit, first circuits, true dictionary, first dictionaries. The same numbers are used for every way of going on.
void many(const Setting*c,u64 seed,i64 from,i64 to,Count*out){int nt=omp_get_max_threads();Count*all=calloc((size_t)nt,sizeof(Count));
  #pragma omp parallel for schedule(dynamic,512)
  for(i64 i=from;i<to;i++){u64 x=seed*1000003ull+(u64)i*0x632BE59BD9B4E019ull;int d[6];for(int k=0;k<6;k++)d[k]=(int)(mix(&x)%(k<3?N:M));
    run(c,d[0],d[1],d[2],c->different?d[3]:0,c->start?d[4]:0,c->start?d[5]:0,(int)(i%PAIRS),&all[omp_get_thread_num()],0);}
  memset(out,0,sizeof(Count));for(int k=0;k<nt;k++)for(size_t i=0;i<sizeof(Count)/8;i++)((u64*)out)[i]+=((u64*)&all[k])[i];
  free(all);}
void trace(const Setting*c,int w,int a,int b,int sigma,int ga,int gb,int pair,int*log){run(c,w,a,b,sigma,ga,gb,pair,0,log);}
int countsize(void){return (int)sizeof(Count);}
int settingsize(void){return (int)sizeof(Setting);}
