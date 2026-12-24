#include "zaj.h"
// Folyékony króm: egymásba olvadó cseppek stúdiófényben, átlátszó háttérrel
#define N 9
static V C[N];static float RR[N];
static inline float smin(float a,float b,float k){float h=clampf(.5f+.5f*(b-a)/k,0,1);return mixf(b,a,h)-k*h*(1-h);}
static float P;
static float map(V p){float d=1e9;for(int i=0;i<N;i++){float q=len(sub(p,C[i]))-RR[i];d=i?smin(d,q,.34f):q;}
  d+=.018f*sinf(5.1f*p.x+P)*sinf(4.7f*p.y-P)*sinf(5.6f*p.z+P*2);return d;}
static V nor(V p){float e=.0015f;return norm(v3(map(v3(p.x+e,p.y,p.z))-map(v3(p.x-e,p.y,p.z)),map(v3(p.x,p.y+e,p.z))-map(v3(p.x,p.y-e,p.z)),map(v3(p.x,p.y,p.z+e))-map(v3(p.x,p.y,p.z-e))));}
static float dob(float u,float v,float cu,float cv,float w,float h,float s){return sstep(w+s,w-s,fabsf(u-cu))*sstep(h+s,h-s,fabsf(v-cv));}
static V env(V d){float el=d.y,az=atan2f(d.x,-d.z);// -z a kamera felé
  float g=mixf(.34f,.80f,sstep(-.9f,.5f,el));V c=v3(g*.97f,g*.985f,g*1.02f);
  float s=sstep(.02f,-.05f,el)*sstep(-.42f,-.30f,el);c=mul(c,1-.93f*s);               // sötét horizont
  float t=sstep(.62f,.70f,el);c=mul(c,1-.55f*t);
  float w=dob(az,el,-1.15f,.36f,.42f,.24f,.03f)+dob(az,el,1.5f,.30f,.28f,.27f,.03f)+dob(az,el,2.7f,.4f,.35f,.15f,.03f);c=add(c,mul(v3(1.0f,1.0f,1.02f),w*1.5f));
  float o=dob(az,el,.55f,-.20f,.62f,.055f,.05f)+.8f*dob(az,el,-2.1f,-.16f,.4f,.09f,.06f);c=add(c,mul(v3(2.6f,.52f,.05f),o));
  float b=dob(az,el,-.2f,.80f,.5f,.035f,.03f);c=add(c,mul(v3(.9f,.95f,1.f),b*1.4f));return c;}
int main(int c,char**v){int W=atoi(v[1]),H=atoi(v[2]),F=atoi(v[3]),SS=atoi(v[4]);float ox=atof(v[5]),oy=atof(v[6]),sc=atof(v[7]);
  float*ki=malloc((size_t)W*H*16);
  for(int f=0;f<F;f++){P=6.2831853f*f/F;
    for(int i=0;i<N;i++){float a=i*2.399f,k=(i%2)?1:-1,m=1+(i%3==0);
      float R=i<3?.34f:.92f+.16f*sinf(P+a);
      C[i]=v3(R*cosf(a+k*.42f*sinf(P+a*1.3f))*1.12f,(i<3?.3f:.78f)*sinf(a*1.7f+.5f*sinf(P*m+a)),(i<3?.3f:.62f)*sinf(a+.6f*cosf(P+a*2)));
      RR[i]=i<3?.62f:.24f+.10f*sinf(a*3.1f)+.05f*sinf(P+a);}
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){float A=0;V S=v3(0,0,0);
      for(int j=0;j<SS;j++)for(int i=0;i<SS;i++){V o=v3(((x+(i+.5f)/SS)/W-ox)*sc*W/H,-((y+(j+.5f)/SS)/H-oy)*sc,-5);V d=norm(v3(o.x*.05f,o.y*.05f,1));
        float t=2.6f;int hit=0;for(int s=0;s<90&&t<8;s++){float q=map(add(o,mul(d,t)));if(q<.0012f){hit=1;break;}t+=q*.85f;}
        if(!hit)continue;V p=add(o,mul(d,t)),n=nor(p),r=sub(d,mul(n,2*dot(d,n)));float w=1;V L=v3(0,0,0);
        for(int b=0;b<3;b++){V q0=add(p,mul(n,.02f));float u=.02f;int h=0;for(int s=0;s<34&&u<3.5f;s++){float q=map(add(q0,mul(r,u)));if(q<.004f){h=1;break;}u+=fmaxf(q,.01f);}
          float fr=.80f+.20f*powf(1-fabsf(dot(n,r)),4);w*=fr;if(!h){L=add(L,mul(env(r),w));w=0;break;}p=add(q0,mul(r,u));n=nor(p);r=sub(r,mul(n,2*dot(r,n)));}
        A+=1;S=add(S,L);}
      float*o=ki+(y*W+x)*4,q=1.f/(SS*SS);o[0]=A?S.x/A:0;o[1]=A?S.y/A:0;o[2]=A?S.z/A:0;o[3]=A*q;}
    fwrite(ki,16,(size_t)W*H,stdout);}
}
