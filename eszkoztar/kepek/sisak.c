#include "zaj.h"
// Alfréd sisakja: matt fekete héj, teljes arcot takaró fényes üveg, két kerek fülmodul, állvédő
static inline float smin(float a,float b,float k){float h=clampf(.5f+.5f*(b-a)/k,0,1);return mixf(b,a,h)-k*h*(1-h);}
static inline float smax(float a,float b,float k){return -smin(-a,-b,k);}
static float ell(V p,V c,V r){V q=sub(p,c);V a=v3(q.x/r.x,q.y/r.y,q.z/r.z),b=v3(a.x/r.x,a.y/r.y,a.z/r.z);float k0=len(a),k1=len(b);return k0*(k0-1)/k1;}
static float cap(V p,V a,V b,float r1,float r2){V pa=sub(p,a),ba=sub(b,a);float h=clampf(dot(pa,ba)/dot(ba,ba),0,1);return len(sub(pa,mul(ba,h)))-mixf(r1,r2,h);}
static float dobozk(V p,V c,V b,float r){V q=sub(p,c);q=v3(fabsf(q.x)-b.x+r,fabsf(q.y)-b.y+r,fabsf(q.z)-b.z+r);V m=v3(fmaxf(q.x,0),fmaxf(q.y,0),fmaxf(q.z,0));return len(m)+fminf(fmaxf(q.x,fmaxf(q.y,q.z)),0)-r;}
static inline float sik(V p,V n,float d){return dot(p,norm(n))-d;}
// az arcüveg körvonala: pajzs, egyenes homlokvonallal, éles halántékkal, az állig szűkülve
static float korvonal(float x,float y){x=fabsf(x);
  float a=y-(.560f-.085f*x);                               // homlokvonal, kifelé kissé lejt
  float b=(x-.735f)*.992f+(y-.10f)*.125f;                    // felső oldal
  float c=(x-.66f)*.80f-(y+.24f)*.60f;                      // pofa
  float d=(x-.24f)*.52f-(y+.735f)*.855f;                    // áll
  return smax(smax(smax(a,b,.07f),smax(c,d,.10f),.09f),-.600f-y,.07f);}
static float heje(V p){V q=p;q.x=fabsf(p.x);float d=ell(q,v3(0,.08f,-.10f),v3(.90f,.98f,1.06f));
  d=smin(d,ell(q,v3(0,-.50f,.10f),v3(.62f,.62f,.90f)),.20f);
  d=smax(d,sik(q,v3(.86f,-.38f,.36f),.800f),.035f);          // pofasík
  d=smax(d,sik(q,v3(.55f,-.83f,.10f),.850f),.025f);          // állkapocssík
  d=smax(d,sik(q,v3(.55f,.80f,.22f),.915f),.040f);           // halántéksík
  d=smax(d,sik(q,v3(0,.80f,.60f),.985f),.030f);              // homloksík
  d=smax(d,-(p.y+.985f),.04f);return d;}
static float uveg(V p){return ell(p,v3(0,-.05f,.03f),v3(.86f,.90f,1.02f));}
enum{HEJ=1,UVEG,KERET,FUL,GYURU,GUMI,ALL};
static float map(V p,int*m){V q=p;q.x=fabsf(p.x);float k=korvonal(p.x,p.y),h=heje(p),ho=h,elol=-p.z;*m=HEJ;
  h=smax(h,-(fmaxf(k,elol)-.048f),.012f);
  // panelvonalak
  if(p.z>-.1f){float v1=fabsf(q.x-(.235f+.24f*(p.y-.58f)))-.0055f;if(p.y>.56f)h=fmaxf(h,-fmaxf(v1,-ho-.024f));
    float v2=fabsf((p.y+.10f)-.55f*(q.x-.70f))-.0055f;if(q.x>.70f)h=fmaxf(h,-fmaxf(v2,-ho-.024f));
    for(int i=0;i<3;i++){float s=(p.y+.62f+.060f*i)-.62f*(q.x-.50f);float r=fmaxf(fabsf(s)-.012f,fabsf(q.x-.545f+.030f*i)-.072f);h=fmaxf(h,-fmaxf(r,-ho-.05f));}}
  float d=h;
  float u=fmaxf(uveg(p),fmaxf(k-.040f,elol));if(u<d){d=u;*m=UVEG;}
  float perem=smax(fabsf(k-.047f)-.017f,fabsf(ho-.016f)-.034f,.014f);perem=fmaxf(perem,elol);if(perem<d){d=perem;*m=KERET;}
  // állvédő: külön előreugró darab a pajzs csúcsa alatt
  float a=smax(ell(q,v3(0,-.52f,.14f),v3(.60f,.60f,.945f)),sik(q,v3(.80f,-.52f,.0f),.560f),.03f);a=smax(a,p.y+.44f-.95f*fmaxf(q.x-.16f,0),.02f);
  a=smax(a,-(k-.088f),.012f);a=smax(a,-(p.y+.965f),.03f);a=smax(a,sik(q,v3(0,-.62f,.78f),1.205f),.03f);a=fmaxf(a,elol);
  for(int i=0;i<3;i++){float g=fmaxf(fabsf(q.x-.050f-.052f*i)-.011f,fabsf(p.y+.800f-.014f*i)-(.062f-.012f*i));a=fmaxf(a,-g);}
  if(a<d){d=a;*m=ALL;}
  // oldalsó modul: karcsú tok, elöl függőleges LED-csíkkal
  V b=v3(q.x-.905f,p.y-.05f,p.z-.02f);b.x+=.10f*b.y*b.y;float t=dobozk(b,v3(0,0,0),v3(.075f,.300f,.30f),.045f);t=smax(t,sik(b,v3(.75f,.65f,0),.235f),.02f);t=smax(t,sik(b,v3(.75f,-.65f,0),.235f),.02f);
  float res=fmaxf(fmaxf(fabsf(b.x-.014f)-.026f,fabsf(b.y)-.182f),-(b.z-.255f));t=fmaxf(t,-res);
  float cs=dobozk(b,v3(.014f,0,.268f),v3(.017f,.172f,.020f),.012f);if(t<d){d=t;*m=FUL;}if(cs<d){d=cs;*m=GYURU;}
  // nyak
  float ny=smin(cap(p,v3(0,-.80f,-.22f),v3(0,-1.7f,-.26f),.47f,.52f),smin(cap(q,v3(.20f,-1.62f,-.30f),v3(1.6f,-2.0f,-.45f),.34f,.40f),9.f,.1f),.30f);if(ny<d){d=ny;*m=GUMI;}
  return d;}
static V nor(V p){int m;float e=.0012f;return norm(v3(map(v3(p.x+e,p.y,p.z),&m)-map(v3(p.x-e,p.y,p.z),&m),map(v3(p.x,p.y+e,p.z),&m)-map(v3(p.x,p.y-e,p.z),&m),map(v3(p.x,p.y,p.z+e),&m)-map(v3(p.x,p.y,p.z-e),&m)));}
static float ab(float u,float v,float cu,float cv,float w,float h,float s){return sstep(w+s,w-s,fabsf(u-cu))*sstep(h+s,h-s,fabsf(v-cv));}
// stúdió: bal oldali nagy ablak, felső csík, jobb hideg élfény
static V env(V d,float ro){float el=d.y,az=atan2f(d.x,d.z);V c=mul(v3(.0085f,.0075f,.0090f),1+.8f*el);
  float s=.02f+ro*.5f;c=add(c,mul(v3(1.f,.97f,.94f),1.55f*ab(az+.35f*el,el,-1.20f,.34f,.17f,.46f,s)/(1+ro*2.5f)));
  c=add(c,mul(v3(1.f,.98f,.96f),.55f*ab(az,el,.0f,.985f,3.2f,.012f+ro*.03f,s*.4f)/(1+ro*2.f)));
  c=add(c,mul(v3(.86f,.92f,1.f),1.25f*ab(az,el,1.62f,.10f,.16f,.62f,s)/(1+ro*2.f)));
  c=add(c,mul(v3(1.f,.34f,.24f),.50f*ab(az,el,-1.95f,-.25f,.22f,.45f,s*2)/(1+ro)));
  c=add(c,mul(v3(1.f,.34f,.24f),.42f*ab(az,el,2.15f,-.30f,.25f,.42f,s*2)/(1+ro)));return c;}
static int men(V o,V d,float t0,float t1,float*T,int*m){float t=t0;for(int i=0;i<260&&t<t1;i++){float q=map(add(o,mul(d,t)),m);if(q<.0009f){*T=t;return 1;}t+=q*.72f;}return 0;}
static float arnyek(V p,V l){float s=1,t=.03f;int m;for(int i=0;i<34&&t<2.2f;i++){float q=map(add(p,mul(l,t)),&m);s=fminf(s,10*q/t);if(s<.02f)return 0;t+=clampf(q,.02f,.12f);}return clampf(s,0,1);}
int main(int c,char**v){int W=atoi(v[1]),H=atoi(v[2]),SS=atoi(v[3]);float sc=atof(v[4]),cy=atof(v[5]);float*ki=calloc((size_t)W*H*7,4);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){V S=v3(0,0,0);float A=0,E=0,G=0;
    for(int j=0;j<SS;j++)for(int i=0;i<SS;i++){V o=v3(((x+(i+.5f)/SS)/W-.5f)*sc*W/H,cy-((y+(j+.5f)/SS)/H-.5f)*sc,4);V d=v3(0,0,-1);float t;int m;
      if(!men(o,d,2.f,6.2f,&t,&m))continue;V p=add(o,mul(d,t)),n=nor(p);
      
      if(m==HEJ||m==KERET||m==FUL){float k=m==HEJ?.030f:.012f;n=norm(add(n,mul(v3(zaj3(p.x*240,p.y*240,p.z*240)-.5f,zaj3(p.x*240+7,p.y*240,p.z*240)-.5f,0),k)));}
      V r=sub(d,mul(n,2*dot(d,n)));float fr=powf(1-clampf(-dot(d,n),0,1),5);
      V alb=m==UVEG?v3(.004f,.004f,.005f):m==GUMI?v3(.006f,.006f,.007f):m==KERET?v3(.016f,.016f,.018f):m==GYURU?v3(.05f,.05f,.05f):m==ALL?v3(.010f,.010f,.012f):v3(.0125f,.0125f,.0145f);
      float ro=m==UVEG?.0f:m==GUMI?.55f:m==KERET?.14f:(m==FUL||m==ALL)?.17f:.22f,F0=m==UVEG?.055f:m==KERET?.30f:m==GUMI?.03f:m==FUL?.16f:.085f;
      float ta=arnyek(add(p,mul(n,.012f)),norm(v3(-.55f,.62f,.56f)));float df=clampf(dot(n,norm(v3(-.55f,.62f,.56f))),0,1)*ta;
      float ao=1;for(int k=1;k<=4;k++){int mm;float hh=.035f*k;ao-=(hh-map(add(p,mul(n,hh)),&mm))*(.9f/k);}ao=clampf(ao,.05f,1);
      V L=add(mul(alb,(df*2.2f+.10f)*ao*1.0f),v3(0,0,0));float occ=1;float t2;int m2;if(men(add(p,mul(n,.012f)),r,.01f,1.6f,&t2,&m2))occ=.12f;
      V e=env(r,ro);float f=F0+(1-F0)*fr*(m==GUMI?.3f:.85f);L=add(L,mul(e,f*occ*ao*(m==UVEG?.34f:2.3f)));
      if(m==UVEG){// belső mélység: a szélek felé világosodó üveg
        float k=-korvonal(p.x,p.y);L=add(L,mul(v3(.010f,.007f,.008f),sstep(.30f,.0f,k)));}
      float g=0; // LED-fény a héjon: két szem és a száj közelítő fényforrásként
      if(m!=UVEG&&m!=GYURU){const V F[5]={{-.30f,.10f,1.12f},{.30f,.10f,1.12f},{0,-.26f,1.10f},{-.92f,.05f,.36f},{.92f,.05f,.36f}};for(int k=0;k<5;k++){V l=sub(F[k],p);float D=dot(l,l);l=mul(l,1/sqrtf(D));float nl=clampf(dot(n,l),0,1);V h=norm(sub(l,d));float sp=powf(clampf(dot(n,h),0,1),30)*(F0*5);g+=(nl*.16f+sp)*(k<3?.30f:.055f)/(.03f+D);}
        V l=v3(0,.9f,.2f);(void)l;}
      if(m==GYURU)g=6;
      float al=1; if(p.y<-.98f)al=sstep(-1.42f,-.98f,p.y);
      S=add(S,mul(L,al));A+=al;E+=g*al;G+=(m==UVEG);}
    float*o=ki+((size_t)y*W+x)*7,q=1.f/(SS*SS);o[0]=S.x*q;o[1]=S.y*q;o[2]=S.z*q;o[3]=A*q;o[4]=E*q;o[5]=G*q;}
  fwrite(ki,4,(size_t)W*H*7,stdout);}
