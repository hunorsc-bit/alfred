#include "zaj.h"
// Folyékony króm: egymásba olvadó cseppek stúdiófényben, átlátszó háttérrel
#define N 9
static V C[N];static float RR[N];
static inline float smin(float a,float b,float k){float h=clampf(.5f+.5f*(b-a)/k,0,1);return mixf(b,a,h)-k*h*(1-h);}
static float P;
#define M 110
static V T[M];static float AM[M];
static float map(V p){float r=len(p);if(r>1.75f)return r-1.62f;V u=mul(p,1/r);float h=0,m=0;
  for(int i=0;i<M;i++){float c=dot(u,T[i]);if(c>.90f){float a=2*(1-c);float e=AM[i]*expf(-sqrtf(a*a*60+a*.9f)*4.4f);h+=e;}}
  h+=.03f*sinf(3*u.x+P)*sinf(3*u.y-P);
  return (r-.86f-h)*.55f;}
static V nor(V p){float e=.0015f;return norm(v3(map(v3(p.x+e,p.y,p.z))-map(v3(p.x-e,p.y,p.z)),map(v3(p.x,p.y+e,p.z))-map(v3(p.x,p.y-e,p.z)),map(v3(p.x,p.y,p.z+e))-map(v3(p.x,p.y,p.z-e))));}
static float dob(float u,float v,float cu,float cv,float w,float h,float s){return sstep(w+s,w-s,fabsf(u-cu))*sstep(h+s,h-s,fabsf(v-cv));}
static V env(V d){float el=d.y,az=atan2f(d.x,-d.z);// -z a kamera felé
  float g=mixf(.34f,.80f,sstep(-.9f,.5f,el));V c=v3(g*.97f,g*.985f,g*1.02f);
  float s=sstep(.02f,-.05f,el)*sstep(-.42f,-.30f,el);c=mul(c,1-.93f*s);               // sötét horizont
  float t=sstep(.62f,.70f,el);c=mul(c,1-.55f*t);
  float al=sstep(-.45f,-.95f,el);c=mul(c,1-.75f*al);
  float w=dob(az,el,-1.15f,.36f,.42f,.24f,.03f)+dob(az,el,1.5f,.30f,.28f,.27f,.03f)+dob(az,el,2.7f,.4f,.35f,.15f,.03f);c=add(c,mul(v3(1.0f,1.0f,1.02f),w*1.5f));
  float o=dob(az,el,.55f,-.20f,.62f,.055f,.05f)+.8f*dob(az,el,-2.1f,-.16f,.4f,.09f,.06f);c=add(c,mul(v3(4.4f,.62f,.06f),o));
  float b=dob(az,el,-.2f,.80f,.5f,.035f,.03f);c=add(c,mul(v3(.9f,.95f,1.f),b*1.4f));return c;}
int main(int c,char**v){int W=atoi(v[1]),H=atoi(v[2]),F=atoi(v[3]),SS=atoi(v[4]);float ox=atof(v[5]),oy=atof(v[6]),sc=atof(v[7]);
  float*ki=malloc((size_t)W*H*16);
  for(int f=0;f<F;f++){P=6.2831853f*f/F;
    for(int i=0;i<M;i++){float y=1-2*(i+.5f)/M,q=sqrtf(1-y*y),a=i*2.3999632f;V t=v3(q*cosf(a),y,q*sinf(a));T[i]=t;
      // két magnes kering a gömb körül: ahol járnak, ott nőnek ki a tüskék
      V m1=norm(v3(cosf(P)*.9f,.55f+.25f*sinf(P),-.75f+.45f*sinf(P))),m2=norm(v3(-.8f+.3f*sinf(P),-.55f-.2f*cosf(P),-.7f*cosf(P+.6f)));
      float k=powf(clampf(.5f+.5f*dot(t,m1),0,1),3.2f)+.8f*powf(clampf(.5f+.5f*dot(t,m2),0,1),4.f);
      AM[i]=.012f+.64f*powf(clampf(k,0,1.1f),1.35f)*(.86f+.14f*sinf(2*P+i*1.7f));}
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){float A=0;V S=v3(0,0,0);
      for(int j=0;j<SS;j++)for(int i=0;i<SS;i++){V o=v3(((x+(i+.5f)/SS)/W-ox)*sc*W/H,-((y+(j+.5f)/SS)/H-oy)*sc,-5);V d=norm(v3(o.x*.05f,o.y*.05f,1));
        float t=3.2f;int hit=0;for(int s=0;s<150&&t<8;s++){float q=map(add(o,mul(d,t)));if(q<.0012f){hit=1;break;}t+=q;}
        if(!hit)continue;V p=add(o,mul(d,t)),n=nor(p),r=sub(d,mul(n,2*dot(d,n)));float w=1;V L=v3(0,0,0);
        for(int b=0;b<3;b++){V q0=add(p,mul(n,.02f));float u=.02f;int h=0;for(int s=0;s<34&&u<2.2f;s++){float q=map(add(q0,mul(r,u)));if(q<.003f){h=1;break;}u+=fmaxf(q,.01f);}
          float fr=.50f+.42f*powf(1-fabsf(dot(n,r)),4);w*=fr;if(!h){L=add(L,mul(env(r),w));w=0;break;}p=add(q0,mul(r,u));n=nor(p);r=sub(r,mul(n,2*dot(r,n)));}
        A+=1;S=add(S,L);}
      float*o=ki+(y*W+x)*4,q=1.f/(SS*SS);o[0]=A?S.x/A:0;o[1]=A?S.y/A:0;o[2]=A?S.z/A:0;o[3]=A*q;}
    fwrite(ki,16,(size_t)W*H,stdout);}
}
