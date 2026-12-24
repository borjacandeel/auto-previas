#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <algorithm>
#include <random>
#include <vector>
#include <cstdint>
using namespace std;
// Escena virtual de 1,5 s. La trayectoria de cámara se adapta al plano.
constexpr int W=WIDTH,H=W/9*16;
constexpr float S=W/2160.f;
static float paso, pulso, exposicion;
static vector<float> curva;
constexpr float tau=6.28318530718f;
inline float fade(float x) { x=clamp(x,0.f,1.f);return x*x*(3-2*x); }
inline float lerp(float a,float b,float t){return a+(b-a)*t;}
inline float exp2n(float a) { return expf(-a*a); }
struct pt {
 float x,y;
 pt operator+(pt t) const {return {x+t.x,y+t.y};}
 pt operator-(pt t) const {return {x-t.x,y-t.y};}
 pt operator*(float s) const {return {x*s,y*s};}
 float len() const {return sqrtf(x*x+y*y);}
};
static const pt screen{W*.5f,H*.5f};
static pt circle(float a) {return {cosf(a),sinf(a)};}
struct Buffer {
 float *d;
 void add(pt p,float w) {
  if(!(p.x>=0&&p.x<W-1&&p.y>=0&&p.y<H-1))return;
  int i=int(p.x),j=int(p.y);float f=p.x-i,g=p.y-j;
  float *dst=d+i+W*j; w*=S*S;
  dst[0]+=w*(1-f)*(1-g);dst[1]+=w*f*(1-g);
  dst[W]+=w*(1-f)*g;dst[W+1]+=w*f*g;
 }
 void ray(pt a,pt b,float w,float g=1){
  if(w<.001f || max(a.x,b.x)<0||min(a.x,b.x)>W||max(a.y,b.y)<0||min(a.y,b.y)>H)return;
  auto r=b-a; float ls=r.len(); int n=int(ls*1.65f)+1;w*=2.f*ls/(n*S);
  for(int m=0;m<n;m++) {
   float t=(m+.5f)/n;add(a+r*t,w*lerp(1.f,g,t));
  }
 }
};
static float pathZ(float t){
 return 1.05f+3.3f*t+1.08f*t*t+.445f*t*t*t + .92f*fade((t-1.21f)/.4f) - .031f*cosf(t*tau/pulso);
}
static pt path(float z) {
 return { .23f*sinf(.61f*z-.9f)+.17f*sinf(z*.25f+.45f),
    .15f*sinf(.77f*z+.3f)+.17f*cosf(z*.40f+.33f) };
}
// Tiempo de la escena -> envolvente del fragmento de audio, con retardo por anillo.
static float kick(float t) {
 float idx=clamp(t*paso,0.f,float(curva.size()-1));
 int i=int(idx);
 return lerp(curva[i],curva[min(i+1,int(curva.size())-1)],idx-i);
}
struct Camera {
 float t,z,f,th;
 pt pos,shift,rot;
 Camera(float t):t(t),z(pathZ(t)),f(2500.f*(1.f-.045f*kick(t)+.055f*sinf(9*t))),th(.31f*sinf(t*3.f+.2f)-.15f){
  pos=path(z)+pt{.085f*cosf(t*6.2f+.1f),.055f*sinf(t*7.f-.8f)};
  rot=circle(th);
  shift=pt{108*sinf(t*4.58f-.43f),182*cosf(t*3.1f+.97f)}*(1-fade((t-1.19f)/.26f));
 }
 pt proj(pt p,float depth) const {
  pt r=p-pos;float sc=f/sqrtf(depth*depth+.11f*(r.x*r.x+r.y*r.y));
  return pt{r.x*rot.x-r.y*rot.y,r.x*rot.y+r.y*rot.x}*(sc*S)+screen+shift*S;
 }
};
static inline float osc(float a,float h,float t) {
 // Large soft lobes punctuated by sharp asymmetric harmonics of a carrier
 float u=6.f*a+h*.47f+t*1.6f;
 float v=16.f*a+.72f*sinf(u)+h*.6f-t*3.3f;
 float env=.12f+.88f*powf(.5f+.5f*cosf(4.f*a+.6f*sinf(3*a+1.3f)+h*.63f-2.f*t),1.25f);
 float tri=sinf(v)+.42f*sinf(2*v+.79f)+.27f*sinf(3*v+.7f)+.145f*sinf(4*v+1.16f);
 return .27f*sinf(u)+.14f*cosf(u*2+1.3f)+env*(tri*.67f+.20f*sinf(53.f*a + .9f*sin(v) +h*.48f+t*5.f)+.09f*sinf(110*a+h*.35f-t*8.f));
}
void ring(Buffer &layer,Camera &c,int idx,float sp,float power,int mode=0){
 float h=idx*sp+.05f+.052f*sinf(idx*2.7f-.1f);
 float z=h-c.z,t=c.t;if(z<.38f||z>19.f)return;
 float intens=power*fade((z-.4f)/.5f)*fade((19-z)/9.f);
 pt mid=path(h);
 float pp=kick(t-.032f*z);
 float amp=.139f+.081f*pp+.032f*sinf(h*2.7f-t*4.2f);
 float R=1.f+.044f*sinf(z*2.3f+t*4.1f)+.052f*pp;
 float twist=.12f*h+.08f*sinf(h*.6f)+.33f*t;
 int N=z<2.6f?2780:z<5?1910:z<10?1158:875;
 float bright=(3.45f+2.6f*pp)*(1.25f+.6f*cosf(.5f*tau*idx))*(.85f+.3f*sinf(t*3.f-h));
 bright*=clamp(3.2f/z,.20f,2.1f);
 float base=intens*bright;
 pt a,b;
 for(int j=0;j<=N;j++) {
  float phi=j*(tau/N);
  float q=osc(phi,h,t);
  float r=R+amp*q;
  pt v=circle(phi+twist);
  pt p=c.proj(mid+v*r,z+.055f*q);
  float mod=.65f+.35f*sinf(3.f*phi-h*.76f+t*6.f);
  float glint=exp2n(sinf(phi*2.0f+h*.62f-t*3.3f)*6.f);
  float lum=base*(mod+.26f+2.0f*glint);
  if(j)layer.ray(a,p,lum);
  a=p;
  if((idx%3)!=1){
   pt w=c.proj(mid+v*(R+amp*q*.72f),z+.035f*q+.095f);
   if(j)layer.ray(b,w,lum*.27f);
   b=w;
  }
 }
}
static void draw(float* lineas,float* streak,float* dust,float* out,float t,int ns) {
 Buffer line{lineas},spark{streak},particles{dust};
 Camera cam(t);
 float shutter=exposicion;
 float step=.52f;
 for(int k=0;k<ns;k++){

  for(int i=0;i<72;i++) {
   float dz=i*step+.05f-cam.z;
   int count=(dz<2.6f?ns:dz<4.f?(ns+1)/2:dz<6.f?(ns+3)/4:dz<10.f?(ns+7)/8:2);
   if(k>=count)continue;
   Camera ct(t+shutter*((k+.5f)/count-.5f));
   ring(line,ct,i,step,(.7f*(1.f-.78f*cosf(tau*(k+.5f)/count)))/count);
  }
 }
 for(int i=0;i<72;i++) ring(line,cam,i,step,.30f);
 mt19937 gen(22941);uniform_real_distribution<float> rand(0,1);auto rng=[&](){return rand(gen);};
 // Speed tails in the annulus and in the foreground
 for(int i=0;i<8800;i++){
  float phi=tau*rng(),r=.25f+1.12f*rng(),z0=rng()*38.f;
  float speed=.8f+rng()*3.8f;
  float lum=.20f+6.f*powf(rng(),4.3f),dur=(.002f+.029f*powf(rng(),2.3f));
  if(i<840){lum*=1.24f;dur*=3.f;}
  float h=z0-speed*t,z=h-cam.z;if(z<.41f||z>13.f)continue;
  pt a=path(h)+circle(phi)*r;
  pt p=cam.proj(a,z);
  float dz=(speed+(pathZ(t+.006f)-pathZ(t-.006f))/.012f)*dur;
  pt b=cam.proj(a,z+dz);
  float light=lum*fade((z-.41f)/.8f)*fade((13.f-z)/6.f)*min(1.4f,3.8f/z)*(.6f+.46f*kick(t));
  spark.ray(p,b,light,.04f);
  particles.add(p,light*8.f);
 }
 // Dust floating from luminous filaments
 for(int i=0;i<10500;i++){
  float phi=tau*rng(),r=.86f+.27f*rng(),h=rng()*29, z=h-cam.z;
  float lum=.7f+35.f*powf(rng(),5.f);
  if(z<.25f||z>8.3f)continue;
  pt a=path(h)+circle(phi+.15f*t)*r;
  pt p=cam.proj(a,z);
  particles.add(p,4.f*lum*fade((z-.25f)/.96f)*fade((8.3f-z)/5.f)*(.64f+.45f*sinf(phi*13.f+t*2.f+h*.6f)));
 }
 auto center=cam.proj(path(cam.z+17.f),17.f);
 out[0]=center.x;out[1]=center.y;out[2]=kick(t);
}
static inline float col(float v){return 255.f*(1-expf(-max(v,0.f)));}
static inline float g(float x){return 1.f/(1.f+x*x);}
static void color(float* l,float* s,float* n,float* low,float* medium,float* high,float* co, uint8_t* result,float t) {
 float kick=co[2], fin=fade((t-1.242f)/.24f), e0=fade((t-1.407f)/.059f), glow=1+.8f*kick+fin*3.9f;
 for(int y=0;y<H;y++){
  float dy=(y-co[1])*.5f/S,y2=(y-H*.5f)/(H*.5f);
  for(int x=0;x<W;x++){
   float dx=(x-co[0])*.5f/S,x2=(x-W*.5f)/(W*.5f),d=sqrtf(dx*dx+dy*dy);
   int i=y*W+x;float e=e0*(1.15f-.4f*fade(d/1024.f));
   float lens=glow*(.72f*g(dy/2.15f)+.20f*g(dy/7.9f)+.14f*g(dy/24.f))*g(dx/321.f);
   lens+=glow*(.031f*g((dy+13)/.8f)*g((dx-85)/285.f)+.045f*g((dy-11)/1.3f)*g((dx+110)/355.f));
   float star=glow*(.66f*g((dx+.39f*dy)/4.3f)+.35f*g((dx-.82f*dy)/5.f)+.34f*g((dy+.5f*dx)/5.f))*g(d/72.f);
   float core=glow*(1.75f*g(d/(31.f+102.f*fin))+4.5f*g(d/(16.f+31.f*fin))+.44f*g(d/110.f)) + lens +star;
   float vignette=1.02f-.14f*(x2*x2+y2*y2);
   float a=l[i],b=s[i],c=n[i];
   float direct=a+.74f*b+.61f*c;
   float aura=.52f*low[i]+.65f*medium[i]+.92f*high[i];
   float haze=.054f*g(d/320.f);
   float red=(1.77f*direct+1.38f*aura+1.30f*core+haze)*vignette;
   float green=(.125f*a+.24f*b+.26f*c+.061f*aura+.49f*core)*vignette;
   float blue=(.19f*a+.16f*b+.18f*c+.10f*aura+.51f*core)*vignette;
   unsigned int h=(i+1)*32093191u+int(t*paso)*1823999u;
   h^=h>>16;h*=0x846ca68b;h^=h>>16;
   float noise=(float(h&255)/255.f+float(h>>24)/255.f-1.f)*3.2f;
   result[3*i+0]=clamp(col(red+e*5.f)+noise+3.f,0.f,255.f);
   result[3*i+1]=clamp(col(green+e*4.4f)+noise+1.f,0.f,255.f);
   result[3*i+2]=clamp(col(blue+e*4.5f)+noise+4.f,0.f,255.f);
  }
 }
}

// Halo en tres escalas. El desenfoque se calcula sobre imágenes reducidas.
using Plane=vector<float>;
static void blur(Plane &data,int w,int h,float sigma) {
 int r=ceilf(3*sigma);
 Plane weights(r*2+1),tmp(w*h);
 float sum=0;
 for(int k=-r;k<=r;k++) {
  weights[k+r]=expf(-.5f*k*k/(sigma*sigma));
  sum+=weights[k+r];
 }
 for(float &v:weights)v/=sum;
 for(int j=0;j<h;j++) {
  for(int x=0;x<w;x++){
   float pixel=0;
   for(int k=-r;k<=r;k++)pixel+=weights[k+r]*data[j*w+clamp(x+k,0,w-1)];
   tmp[j*w+x]=pixel;
  }
 }
 fill(data.begin(),data.end(),0.f);
 for(int j=0;j<h;j++)for(int k=-r;k<=r;k++) {
  const float *row=tmp.data()+clamp(j+k,0,h-1)*w;
  float *dst=data.data()+j*w;
  for(int x=0;x<w;x++)dst[x]+=weights[k+r]*row[x];
 }
}
static Plane halo(const Plane &a,int down,float radius) {
 int w=(W+down-1)/down,h=(H+down-1)/down;
 Plane small(w*h),full(W*H);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++)small[(y/down)*w+x/down]+=a[y*W+x];
 for(int j=0;j<h;j++)for(int i=0;i<w;i++)
  small[j*w+i]/=min(down,W-i*down)*min(down,H-j*down);
 blur(small,w,h,radius);
 for(int y=0;y<H;y++){
  float v=clamp((y+.5f)/down-.5f,0.f,float(h-1));
  int j=int(v),k=min(h-1,j+1);
  for(int x=0;x<W;x++){
   float u=clamp((x+.5f)/down-.5f,0.f,float(w-1));
   int i=int(u),n=min(w-1,i+1);
   full[y*W+x]=lerp(lerp(small[j*w+i],small[j*w+n],u-i),
                    lerp(small[k*w+i],small[k*w+n],u-i),v-j);
  }
 }
 return full;
}

int main(int argc,char **argv){
 if(argc!=5)return 2;
 int count=atoi(argv[1]),fps=atoi(argv[2]),samples=atoi(argv[4]);
 paso=count/1.5f;
 pulso=paso>0?60.f*fps/(atof(argv[3])*paso):1.f;
 exposicion=.78f/paso;
 curva.resize(count);
 for(float &v:curva)if(scanf("%f",&v)!=1)return 3;
 Plane line(W*H),trail(W*H),dust(W*H),mix(W*H);
 vector<uint8_t> rgb(W*H*3);
 for(int i=0;i<count;i++) {
  float t=i/paso,co[4]{};
  fill(line.begin(),line.end(),0.f);
  fill(trail.begin(),trail.end(),0.f);
  fill(dust.begin(),dust.end(),0.f);
  draw(line.data(),trail.data(),dust.data(),co,t,samples);
  blur(line,W,H,1.37f*S);
  blur(trail,W,H,.95f*S);
  blur(dust,W,H,1.82f*S);
  for(int k=0;k<W*H;k++)mix[k]=line[k]+trail[k]+dust[k];
  Plane low=halo(mix,4,2.4f*S),medium=halo(mix,16,2.1f*S),high=halo(mix,48,2.8f*S);
  // El destello culmina a dos fotogramas del corte y cae justo antes de salir.
  float tone=min(t,1.466f);
  if(i==count-1)tone=1.43f;
  color(line.data(),trail.data(),dust.data(),low.data(),medium.data(),high.data(),co,rgb.data(),tone);
  if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size())return 4;
 }
}
