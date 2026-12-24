#include "zaj.h"
// Schwarzschild-fekete lyuk: fotonpályák, hajlított anyagkorong, Doppler-fényesedés
#define MAXK 3
typedef struct{float r,phi,g,a;}Kor;
static float korong(float r,float phi,float t,float RI,float RO){
  float om=5.2f*powf(r/RI,-1.5f),s=0;
  for(int k=0;k<2;k++){float a=t+k*.5f;a-=floorf(a);float w=1-fabsf(1-2*a),p=phi-om*(a-.5f)*1.5f,c=cosf(p),q=sinf(p);
    float n=fbm(r*3.4f+k*31,c*1.7f+k*9,q*1.7f,5),m=fbm(r*11.f+k*7,c*2.6f,q*2.6f+k*5,3);
    s+=w*(powf(clampf(n*1.55f,0,2),2.4f)*.95f+.55f*powf(m,2.2f));}
  return s;}
int main(int c,char**v){
  int W=atoi(v[1]),Hh=atoi(v[2]),F=atoi(v[3]),SS=atoi(v[4]);float ox=atof(v[5]),oy=atof(v[6]),fov=atof(v[7]),inc=atof(v[8]),dol=atof(v[9]);
  int w=W*SS,h=Hh*SS;float RI=2.7f,RO=12.5f,D=30;
  Kor*K=calloc((size_t)w*h*MAXK,sizeof(Kor));V*bg=malloc((size_t)w*h*sizeof(V));unsigned char*el=calloc((size_t)w*h,1);
  V cam=v3(0,D*sinf(inc),-D*cosf(inc)),fw=norm(mul(cam,-1)),rt=norm(cross(v3(0,1,0),fw)),up=cross(fw,rt);{float cd=cosf(dol),sd=sinf(dol);V r2=add(mul(rt,cd),mul(up,sd)),u2=sub(mul(up,cd),mul(rt,sd));rt=r2;up=u2;}
  #pragma omp parallel for schedule(dynamic,8)
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){
    float px=((x+.5f)/w-ox)*fov*w/h,py=-((y+.5f)/h-oy)*fov;V d=norm(add(fw,add(mul(rt,px),mul(up,py)))),p=cam;float h2=dot(cross(p,d),cross(p,d));int n=0;size_t id=(size_t)y*w+x;
    for(int i=0;i<900;i++){float r2=dot(p,p),r=sqrtf(r2);if(r<1.01f){el[id]=1;break;}if(r>45&&dot(p,d)>0)break;
      float dt=clampf(.035f*r,.012f,.9f);if(fabsf(p.y)<1.2f&&r<RO+1)dt=fminf(dt,.09f*r);V a=mul(p,-1.5f*h2/(r2*r2*r));V dm=add(d,mul(a,dt*.5f)),q=add(p,mul(dm,dt));
      if(p.y*q.y<0&&n<MAXK){float f=p.y/(p.y-q.y);V s=add(p,mul(sub(q,p),f));float R=sqrtf(s.x*s.x+s.z*s.z);if(R>RI*.92f&&R<RO){V vk=norm(v3(-s.z,0,s.x));float b=sqrtf(.5f/(R-1)),cs=dot(vk,norm(dm));
          float g=sqrtf(1-1.5f/R)/(1+b*cs*.92f);Kor*k=&K[id*MAXK+n];k->r=R;k->phi=atan2f(s.z,s.x);k->g=g;k->a=sstep(RI*.92f,RI*1.12f,R)*(1-sstep(RO*.62f,RO,R));n++;}}
      p=q;r2=dot(p,p);r=sqrtf(r2);a=mul(p,-1.5f*h2/(r2*r2*r));d=add(dm,mul(a,dt*.5f));}
    bg[id]=norm(d);}
  float*ki=malloc((size_t)W*Hh*3*4);
  for(int f=0;f<F;f++){float t=(float)f/F;
    #pragma omp parallel for schedule(dynamic,8)
    for(int Y=0;Y<Hh;Y++)for(int X=0;X<W;X++){float R=0,G=0,B=0;
      for(int j=0;j<SS;j++)for(int i=0;i<SS;i++){size_t id=(size_t)(Y*SS+j)*w+X*SS+i;float tr=1;
        for(int k=0;k<MAXK;k++){Kor*q=&K[id*MAXK+k];if(q->a<=0)continue;float e=korong(q->r,q->phi,t,RI,RO);float hom=powf(RI/q->r,1.35f),be=powf(q->g,3.1f),I=e*hom*be*q->a*5.2f;
          float T=clampf(hom*1.05f*powf(q->g,1.5f),0,1.6f);// meleg arany a szélén, fehér a peremén
          R+=tr*I*1.0f;G+=tr*I*mixf(.34f,.86f,clampf(T,0,1));B+=tr*I*mixf(.10f,.66f,clampf(T*T,0,1));tr*=1-clampf(.62f*e*q->a,0,.93f);}
        if(!el[id]){V d=bg[id];float th=acosf(clampf(d.y,-1,1))*150,ph=atan2f(d.z,d.x)*150;int a=floorf(th),b=floorf(ph);float s=hash(a,b,3);if(s>.985f){float dx=th-a-.5f,dy=ph-b-.5f,I=expf(-(dx*dx+dy*dy)*26)*powf((s-.985f)/.015f,4)*2.4f;float c=hash(b,a,9);R+=tr*I*(.7f+.5f*c);G+=tr*I*.86f;B+=tr*I*(1.25f-.5f*c);}
          float n=fbm(d.x*2.2f+4,d.y*3.f,d.z*2.2f,5);n=powf(clampf(n-.42f,0,1),1.7f)*.15f;R+=tr*n*.55f;G+=tr*n*.35f;B+=tr*n*.95f;}}
      float*o=ki+(Y*W+X)*3,q=1.f/(SS*SS);o[0]=R*q;o[1]=G*q;o[2]=B*q;}
    fwrite(ki,4,(size_t)W*Hh*3,stdout);}
}
