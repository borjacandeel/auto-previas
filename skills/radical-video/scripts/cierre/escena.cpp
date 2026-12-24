// Render del cierre. Coordenadas de diseño en 2160 × 3840. Las texturas RGBA
// premultiplicadas se generan temporalmente en cierre.py, junto a noise.raw.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
using namespace std;
constexpr int W=ANCHO, H=W*16/9, S=(W>=1080 && W%4==0)?4:2;
constexpr int BW=(W+S-1)/S+1, BH=(H+S-1)/S+1;
constexpr float ratio=W/2160.f;
using u8=unsigned char;
using uint32=unsigned int;
using V=float __attribute__((vector_size(16)));
V rgbf(float r,float g,float b,float a=0){return V{r,g,b,a};}
V lerp(V a,V b,float t){return a+(b-a)*t;}
float lerp(float a,float b,float t){return a+(b-a)*t;}
float clamp1(float a){return min(1.f,max(a,0.f));}
float sq(float a){return a*a;}
float ease(float x){x=clamp1(x);return x*x*(3-2*x);}
float out(float x){x=1-clamp1(x);return 1-sq(sq(x));}
float bell(float x){return abs(x)>4.f?0.f:expf(-sq(x));}
float rb(float x,float y){return 1.f/(1+x*x+y*y);}
float frac(float x){return x-floorf(x);}
float tr(float t,float lo,float hi){return clamp1((t-lo)/(hi-lo));}
V frame[H][W],bg[BH][BW];
u8 image[H][W][3],noise[1024][1024];
V pixel(const u8* a){return rgbf(a[0],a[1],a[2],a[3]);}
float sample(float x,float y){
 x=1023-fabsf(fmodf(x+4092.f,2046.f)-1023.f);
 y=1023-fabsf(fmodf(y+4092.f,2046.f)-1023.f);
 int u=min(1022,int(x)),v=min(1022,int(y));float q=x-u,s=y-v;
 return lerp(lerp(noise[v][u],noise[v][u+1],q),lerp(noise[v+1][u],noise[v+1][u+1],q),s)/255.f;
}
enum Layer{EMBLEM,RAD,KRI,PLATFORM,OFFER,URL};
struct Asset{
 int w,h,L;vector<u8> vec;
 Asset(const char* name,int l):L(l){
  FILE* f=fopen(name,"rb");
  if(!f || fread(&w,4,1,f)!=1 || fread(&h,4,1,f)!=1 || w<1 || h<1 || w>4096 || h>4096) exit(2);
  vec.resize(w*h*4);
  if(fread(vec.data(),1,vec.size(),f)!=vec.size()) exit(2);
  fclose(f);
 }
 void draw(float t,float cx,float cy,float zoom,float alpha,float shine,float pulse){
  if(alpha<.001 || w<2 || h<2)return;
  cx*=ratio;cy*=ratio;shine*=ratio;
  float x0=cx-w*.5f*zoom, y0=cy-h*.5f*zoom;
  int i0=max(0,(int)ceilf(x0)),i1=min(W,(int)floorf(x0+(w-1)*zoom));
  int j0=max(0,(int)ceilf(y0)),j1=min(H,(int)floorf(y0+(h-1)*zoom));
  float iz=1.f/zoom;
  float shineWidth=ratio*(L==EMBLEM?325.f:L==OFFER?215.f:186.f);
  float strength=L==EMBLEM?.78f:L==OFFER?.36f:L==KRI?.5f:L==RAD?.27f:.15f;
  for(int j=j0;j<j1;j++){
   float yf=(j-y0)*iz;int v=clamp(int(yf),0,h-2); float ty=yf-v;
   const u8* r=vec.data()+4*w*v;
   float xshine=shine-(j-cy)*(L==EMBLEM?.7f:.32f);
   for(int i=i0;i<i1;i++){
    auto& p=frame[j][i]; float xf=(i-x0)*iz; int u=clamp(int(xf),0,w-2); float tx=xf-u;
    auto a=r+4*u,b=a+4*w;

    V front=lerp(lerp(pixel(a),pixel(a+4),tx),lerp(pixel(b),pixel(b+4),tx),ty);
    float m=front[3]/255.f;
    float g=bell((i-xshine)/shineWidth)+.38f*bell(((i-xshine)/ratio+130)/35.f);
    float s=(g*strength+pulse);
    if(L==OFFER)s*=min(1.f,front[0]/110.f);
    front+=rgbf(255,215,203)*(m*s);
    p=p*(1.f-alpha*m)+front*alpha;
   }
  }
 }
}emblem("emblem.raw",EMBLEM),rad("rad.raw",RAD),kri("kri.raw",KRI),platform("platform.raw",PLATFORM),offer("offer.raw",OFFER),url("url.raw",URL);
void background(float t){
 float hit=bell((t-.127f)/.066f),hit2=bell((t-.484f)/.078f);
 float ang=.38f+.11f*sinf(t*1.72f),ang2=.52f+.12f*sinf(t*1.42f+.77f);
 float sourceL=-.365f-.08f*sinf(t*1.94f);
 float sourceR=.365f+.1f*sinf(t*1.46f+.5f);
 for(int j=0;j<BH;j++)for(int i=0;i<BW;i++){
  float x=(i*S-W*.5f)/W,y=(j*S-950.f*ratio)/W;
  float du=i*(S*.25f/ratio),dv=j*(S*.25f/ratio);
  float haze1=sample(du*1.25f+29*t,dv*.98f+37*t);
  float haze2=sample(du*1.71f-36*t,dv*1.16f+20*t);
  float hz=.18f+haze1*.98f+haze2*.57f;
  float u=x+ang*(y+.42f),v=x-ang2*(y+.42f);
  float l1=bell((u-sourceR)/.104f)+.52f*bell((u-sourceR+.061f)/.023f)+.36f*bell((u-sourceR+.091f)/.009f);
  float l2=bell((v-sourceL)/.113f)+.5f*bell((v-sourceL-.052f)/.027f)+.28f*bell((v-sourceL-.085f)/.013f);
  float shaft=(l1+l2)*bell((y+.34f)/.48f);
  float fog=rb(x*2.7f,(y-.18f)*1.87f);
  float rr=rb(x*7.f,y*6.8f);
  float bloom=rb(x*3.6f,(y-.4f)*8.f);
  float foot=rb(x*3.75f,(y-.765f)*7.f);
  float vig=1-.48f*sq(x/.5f);
  V base=rgbf(3.5,3.8,7.3);
  base+=rgbf(113,6.1,17)*(vig*hz*(.068f*fog+(.21f+hit*.51f)*rr+.09f*bloom+.18f*foot+(.21f+hit*.19f)*shaft));
  base+=rgbf(152,6,24)*(bell(y/.011f)*bell(x/.4f)*hit*.55f+hit*rr);
  base+=rgbf(131,3,14)*(hit2*foot*.58f);
  float gy=(j*S-3020.f*ratio)/W;
  if(gy>-.2f){
   float glow=bell(gy/.065f)*bell(x/.66f);
   V hum=rgbf(180,9,23)*(glow*hz*.15f);
   if(gy>0){
    float z=1.f/(gy+.115f);
    float lineX=abs(frac(x*z*2.3f+.5f)-.5f);
    float lineY=abs(frac(z*1.43f+t*.17f+.5f)-.5f);
    float grid=bell(lineX/.012f)+bell(lineY/.019f);
    float ref=bell(x/.24f)*(.64f+.65f*haze2)*bell(gy/.25f);
    float grit=sample(du*.6f+15,dv*4.f+t*26);
    hum+=rgbf(178,4,18)*(ref*(.03f+.08f*grit)+grid*.08f*bell(gy/.31f)*ease(gy/.12f));
   }
   base+=hum;
  }
  bg[j][i]=base;
 }
 for(int j=0;j<H;j++){
  float v=(j%S)*(1.f/S);
  for(int k=0;k<W/S;k++){
   V a=lerp(bg[j/S][k],bg[j/S+1][k],v),b=lerp(bg[j/S][k+1],bg[j/S+1][k+1],v);
   for(int m=0;m<S;m++)frame[j][k*S+m]=lerp(a,b,m*(1.f/S));
  }
 }
}
void flare(float cx,float cy,float w,float h,float amp,float skew=0.f,V color=rgbf(252,56,51)){
 if(amp<.005f)return;
 cx*=ratio;cy*=ratio;w=max(.62f,w*ratio);h=max(.62f,h*ratio);
 int i0=max(0,int(cx-2.7f*(w+h*abs(skew)))),i1=min(W,int(cx+2.7f*(w+h*abs(skew))+1));
 int j0=max(0,int(cy-2.7f*h)),j1=min(H,int(cy+2.7f*h+1));
 for(int j=j0;j<j1;j++){
  float y=(j-cy)/h,dx=(j-cy)*skew;
  float k=amp*bell(y);
  float x0=cx+dx;
  int im=max(i0,int(x0-2.7f*w)),ix=min(i1,int(x0+2.7f*w+1));
  for(int i=im;i<ix;i++)frame[j][i]+=color*(k*bell((i-x0)/w));
 }
}
void star(float cx,float cy,float size,float amp){
 if(amp<.01f)return;
 flare(cx,cy,187*size,63*size,.52f*amp);
 flare(cx,cy,585*size,4*size,.48f*amp);
 flare(cx,cy,120*size,1.9f*size,.96f*amp,0,rgbf(255,197,174));
 flare(cx,cy,48*size,13*size,.83f*amp,0,rgbf(255,159,114));
 flare(cx,cy,10*size,10*size,1.6f*amp,0,rgbf(255,255,255));
}
void sparks(float t,bool fg){
 mt19937 gen(fg?888:1470);
 auto rd=[&](){return float(gen()*(1./4294967296.));};
 for(int i=0;i<(fg?109:427);i++){
  float z=rd(),dx=rd()*210-105,dy=50+180*rd();
  float cx=frac(rd()+dx*t/2160)*2160,cy=frac(rd()-(dy*t+20*sinf(1.7f*t))/3840)*3840;
  float q=.61f+.3f*sinf(t*(2+rd()*4)+rd()*6.28f);
  float r=(1.9f+6.f*z)*(fg?1.8f:.7f);
  float amp=q*(.45f+rd()*.78f);
  float slope=-dx/dy+.21f;
  if(fg){
   amp*=ease((abs(cx-1080.f)-2160*.34f)/(2160*.15f))+.3f*ease((abs(cy-1824.f)-3840*.32f)/(3840*.12f));
   if(z>.65f){amp*=.19f;r*=2.6f;}
   else amp*=.94f;
  }else if(z>.8f){amp*=.15f;r*=2.95f;}
  float protect=0.82f*bell((cx-1080.f)/735.f)*(bell((cy-2695)/123.f)+bell((cy-2054)/90.f));
  amp*=.91f*(1-clamp1(protect));
  flare(cx,cy,r*3.3f,r*3.3f,.13f*amp,0,rgbf(255,10,26));
  flare(cx,cy,r,r*(z>.65?1.f:1.75f),amp,z>.65?0:slope,rgbf(255,35,46));
  if(z<.65f)flare(cx,cy,r*.56f,r*.93f,amp*.74f,slope,rgbf(255,124,83));
 }
}
void motion(int top, int bottom, float velocity){
  top*=ratio;bottom*=ratio;
  int radius=abs(velocity)*.102f*ratio; if(radius<1)return;
  int bias=radius*.11f*(velocity<0?-1:1);
  V temp[W+1];
  for(int n=0;n<2;n++)for(int j=top;j<bottom;j++){
    float fade=ease(min(j-top,bottom-j)/(18.f*ratio));
    temp[0]=V{};
    for(int i=0;i<W;i++)temp[i+1]=temp[i]+frame[j][i];
    for(int i=0;i<W;i++){
      V blurred;
      for(int k=0;k<4;k++){
        int idx=i+bias*(k==0?1:-1);
        int a=max(0,idx-radius),b=min(W,idx+radius+1);
        blurred[k]=(temp[b][k]-temp[a][k])/(b-a);
      }
      frame[j][i]=lerp(frame[j][i],blurred,fade*.925f);
    }
  }
}
void output(float t){
 uint32 q=99901u+uint32(t*12000);
 float fade=out(t/.24f);
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
  V p=frame[j][i];
  q=q*1664525u+1013904223u;
  float g=((int)(q>>24)-127.f)*.014f;
  for(int k=0;k<3;k++)image[j][i][k]=uint8_t(max(0.f,min(255.f,(p[k]+g)*fade+.5f)));
 }
 if(fwrite(image,1,sizeof(image),stdout)!=sizeof(image)) exit(3);
}
void draw(float t,bool cta,bool hasPlatform){
 background(t);
 sparks(t,false);
 float hit=bell((t-.132f)/.046f),hit2=bell((t-.488f)/.057f);
 float d=(t-.36f)*.011f;
 float logo=out(t/.245f),scale=1.f-d*.64f+(1-logo)*.54f+hit*.03f;
 float eg=940.f+40*d;
 emblem.draw(t,1080,eg,scale,logo,1080+(t-1.6f)*1600,hit*.9f);
 float r=out((t-.093f)/.302f),k=out((t-.158f)/.283f);
 float shine=1080+(t-.84f)*3000;
 rad.draw(t,1080-(1-r)*1340,1490-150*d,1+d,r,shine,hit*.2f);
 kri.draw(t,1080+(1-k)*1350,1793+150*d,1+d,k,shine-88,hit2*.083f);
 motion(1320,1650,1340*(out((t-.093f+.01667f)/.302f)-out((t-.093f-.01667f)/.302f)));
 motion(1630,1960,-1350*(out((t-.158f+.01667f)/.283f)-out((t-.158f-.01667f)/.283f)));
 float line=out((t-.22f)/.26f),ct=out((t-.234f)/.275f),ur=out((t-.291f)/.195f);
 platform.draw(t,1080,2054+98*(1-line)+395*d,1+d,line,shine-130,0);
 offer.draw(t,1080,(hasPlatform?2460:2250)+215*(1-ct)+75*d,1+d+hit2*.023f,ct,1080+(t-1.86f)*2500,hit2*.27f);
 url.draw(t,1080,(cta?2695:2440)-(hasPlatform?0:210)+177*(1-ur)+177*d,1+d,ur,0,0);
 star(1110+(t-.124f)*1980,eg-38,1.8f,hit);
 star(1906+18*d,1359-200*d,1.f,bell((t-1.114f)/.104f)*.51f);
 star(279.f,1921+200*d,.82f,bell((t-.594f)/.109f)*.72f);
 if(cta)star(447.f,hasPlatform?2365:2155,.89f,hit2*.79f+bell((t-1.596f)/.097f)*.44f);
 if(cta)star(1703.f,hasPlatform?2553:2343,.86f,bell((t-2.138f)/.112f)*.83f);
 sparks(t,true);
 output(t);
}
int main(int argc,char** argv){
 if(argc!=2)return 2;
 FILE* f=fopen("noise.raw","rb");
 if(!f || fread(noise,1,sizeof(noise),f)!=sizeof(noise))return 2;
 fclose(f);
 int n=atoi(argv[1]);
 for(int frameNo=0;frameNo<n;frameNo++){
  draw(2.5f*frameNo/n,offer.w>1,platform.w>1);
 }
 return fflush(stdout)==0?0:3;
}
