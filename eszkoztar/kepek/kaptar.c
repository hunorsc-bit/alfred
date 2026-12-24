#include "zaj.h"
// Hatszöges oszlopmező: fényes sötét fém, belülről világító cellák
typedef struct{int q,r;float h;V c;float e;}Fel;   // világító cellák
#define IB {.36f,.17f,1.f}
#define BO {1.f,.40f,.05f}
#define JE {.62f,.72f,1.f}
#ifdef TEL
static Fel L[]={ {0,0,2.7f,IB,1.9f},{-2,3,1.5f,JE,.42f},{2,1,1.9f,IB,1.3f},{-2,0,1.8f,BO,1.35f},{2,-2,1.4f,JE,.42f},{0,4,1.6f,JE,.38f},{0,-3,1.3f,IB,1.1f} };
#else
static Fel L[]={ {0,0,2.9f,IB,1.9f},{-4,4,1.6f,JE,.42f},{-3,0,2.0f,BO,1.35f},{4,-1,1.9f,IB,1.3f},{3,-4,1.4f,JE,.42f},{0,3,1.9f,JE,.42f},{-7,4,1.5f,IB,1.1f} };
#endif
#define NL 7
static float P;static const float S3=1.7320508f;
static inline void cella(float x,float z,int*q,int*r){float a=x*2/3,b=(-x/3+S3/3*z),c=-a-b;float ra=roundf(a),rb=roundf(b),rc=roundf(c),da=fabsf(ra-a),db=fabsf(rb-b),dc=fabsf(rc-c);if(da>db&&da>dc)ra=-rb-rc;else if(db>dc)rb=-ra-rc;*q=ra;*r=rb;}
static inline void koz(int q,int r,float*x,float*z){*x=1.5f*q;*z=S3*(r+q*.5f);}
static inline int fel(int q,int r){for(int i=0;i<NL;i++)if(L[i].q==q&&L[i].r==r)return i;return -1;}
static float mag(int q,int r){int k=fel(q,r);if(k>=0)return L[k].h+.10f*sinf(P+k*1.9f);float a=hash(q,r,5),x,z;koz(q,r,&x,&z);return .30f+.75f*a*a+.16f*sinf(P+.55f*x+.4f*z)+.10f*sinf(2*P-.6f*z+a*6);}
static inline float hexd(float x,float z){x=fabsf(x);z=fabsf(z);return fmaxf(x*.8660254f+z*.5f,z);} // apotéma-távolság
static float tav(V p,float cx,float cz,float h){float a=hexd(p.x-cx,p.z-cz)-.795f+.05f,b=p.y-h+.05f;float ax=fmaxf(a,0),bx=fmaxf(b,0);return sqrtf(ax*ax+bx*bx)+fminf(fmaxf(a,b),0)-.05f;}
static int metsz(V o,V d,float tmax,float*tt,int*Q,int*R){float t=*tt;for(int s=0;s<170&&t<tmax;s++){V p=add(o,mul(d,t));if(p.y>3.4f&&d.y>=0)return 0;int q,r;cella(p.x,p.z,&q,&r);float cx,cz;koz(q,r,&cx,&cz);float h=mag(q,r),e=tav(p,cx,cz,h);if(p.y<0)return 0;if(e<.0015f){*tt=t;*Q=q;*R=r;return 1;}
    float hat=.8660254f-hexd(p.x-cx,p.z-cz)+.012f; // cellahatárig
    t+=p.y>3.4f?fmaxf(p.y-3.38f,.02f)/fmaxf(-d.y,.05f)*.98f+.002f:fminf(e,hat<.012f?.012f:hat);}return 0;}
static V nor(V p,float cx,float cz,float h){float e=.002f;return norm(v3(tav(v3(p.x+e,p.y,p.z),cx,cz,h)-tav(v3(p.x-e,p.y,p.z),cx,cz,h),tav(v3(p.x,p.y+e,p.z),cx,cz,h)-tav(v3(p.x,p.y-e,p.z),cx,cz,h),tav(v3(p.x,p.y,p.z+e),cx,cz,h)-tav(v3(p.x,p.y,p.z-e),cx,cz,h)));}
static V eg(V d){float s=sstep(.55f,.98f,d.y)*sstep(.75f,.2f,fabsf(d.x+.25f));return mul(v3(.62f,.70f,.78f),.010f+.17f*s);}
static V szin(V p,V d,V n,int q,int r,float h,int mely){float cx,cz;koz(q,r,&cx,&cz);int k=fel(q,r);float a=hexd(p.x-cx,p.z-cz),teto=sstep(.6f,.9f,n.y);
  V alap=mul(v3(.030f,.031f,.040f),.6f+.8f*hash(q,r,8));V o=v3(0,0,0);
  for(int i=0;i<NL;i++){float lx,lz;koz(L[i].q,L[i].r,&lx,&lz);if(i==k)continue;V l=sub(v3(lx,mag(L[i].q,L[i].r)+.35f,lz),p);float D=dot(l,l);l=mul(l,1/sqrtf(D));float nl=clampf(dot(n,l)*.8f+.2f,0,1);V H=norm(sub(l,d));float sp=powf(clampf(dot(n,H),0,1),60)*1.4f;o=add(o,mul(L[i].c,L[i].e*(nl*.55f+sp)*3.0f/(1+D*.55f)));}
  V kul=norm(v3(-.45f,.8f,-.35f));float dl=clampf(dot(n,kul),0,1);V H=norm(sub(kul,d));
  V c=v3(alap.x*(dl*.50f)+o.x*.16f,alap.y*(dl*.52f)+o.y*.16f,alap.z*(dl*.62f)+o.z*.16f);c=add(c,mul(v3(.6f,.7f,.8f),.10f*powf(clampf(dot(n,H),0,1),90)));
  float ao=clampf(.35f+(p.y-(h-1.1f))*.7f,.12f,1);c=mul(c,ao);
  if(k>=0){float gy=sstep(.70f,.735f,a)*sstep(.80f,.76f,a)*teto,be=(1-sstep(.50f,.56f,a))*teto,old=(1-teto)*expf(-(h-p.y)*2.3f)*.55f;float pul=.86f+.14f*sinf(2*P+k*2.1f);
    c=add(c,mul(L[k].c,L[k].e*pul*(gy*3.6f+be*(.34f+.5f*a)+old*1.2f)));}
  else{float gy=sstep(.735f,.75f,a)*sstep(.79f,.77f,a)*teto;c=add(c,mul(v3(.25f,.28f,.42f),gy*.11f));}
  return c;}
int main(int c,char**v){int W=atoi(v[1]),H=atoi(v[2]),F=atoi(v[3]),SS=atoi(v[4]);float ox=atof(v[5]),oy=atof(v[6]),fov=atof(v[7]),dol=atof(v[8]),fo=atof(v[9]),D=atof(v[10]);
  V cel=v3(0,.8f,0),cam=add(cel,mul(v3(sinf(fo)*cosf(dol),sinf(dol),-cosf(fo)*cosf(dol)),D)),fw=norm(sub(cel,cam)),rt=norm(cross(v3(0,1,0),fw)),up=cross(fw,rt);
  P=0;for(int i=0;i<NL;i++){float x,z;koz(L[i].q,L[i].r,&x,&z);V w=sub(v3(x,L[i].h,z),cam);float zz=dot(w,fw);fprintf(stderr,"cella %d: %.0f %.0f\n",i,(ox+dot(w,rt)/zz/fov*H/W)*W,(oy-dot(w,up)/zz/fov)*H);}
  float*ki=malloc((size_t)W*H*12);
  for(int f=0;f<F;f++){P=6.2831853f*f/F;
    #pragma omp parallel for schedule(dynamic,6)
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){V S=v3(0,0,0);
      for(int j=0;j<SS;j++)for(int i=0;i<SS;i++){float px=((x+(i+.5f)/SS)/W-ox)*fov*W/H,py=-((y+(j+.5f)/SS)/H-oy)*fov;V d=norm(add(fw,add(mul(rt,px),mul(up,py))));
        float t=fmaxf((cam.y-3.4f)/fmaxf(-d.y,.01f),0);int q,r;V col=v3(0,0,0);
        if(metsz(cam,d,60,&t,&q,&r)){V p=add(cam,mul(d,t));float cx,cz;koz(q,r,&cx,&cz);float h=mag(q,r);V n=nor(p,cx,cz,h);col=szin(p,d,n,q,r,h,0);
          V rr=sub(d,mul(n,2*dot(d,n)));float fr=.10f+.75f*powf(1-clampf(-dot(d,n),0,1),4);float t2=.02f;int q2,r2;V rc;V p2=add(p,mul(n,.01f));
          if(rr.y<.98f&&metsz(p2,rr,9,&t2,&q2,&r2)){V k=add(p2,mul(rr,t2));koz(q2,r2,&cx,&cz);float h2=mag(q2,r2);rc=szin(k,rr,nor(k,cx,cz,h2),q2,r2,h2,1);}else rc=eg(rr);
          col=add(col,mul(rc,fr));float R=sqrtf(p.x*p.x+p.z*p.z*1.25f);col=mul(col,1-sstep(6.5f,15.f,R)*.93f);}
        S=add(S,col);}
      float*o=ki+(y*W+x)*3,g=1.f/(SS*SS);o[0]=S.x*g;o[1]=S.y*g;o[2]=S.z*g;}
    fwrite(ki,12,(size_t)W*H,stdout);}
}
