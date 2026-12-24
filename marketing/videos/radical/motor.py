"""Motor 3D del vídeo n08 (ModernGL): placas de cristal con la interfaz real, luz, partículas, onda 3D, rótulos por letra
y posproceso (profundidad de campo, halo en 5 escalas, grano, viñeta). Todo es función del instante t: mismo t → misma imagen.

Sigue la dirección visual de la skill radical-video (negros profundos, bordes rojos, brillo controlado, blancos legibles).
"""
from __future__ import annotations
import math
import os
from pathlib import Path
os.environ.setdefault("MESA_SHADER_CACHE_DISABLE", "true")   # la caché de otra máquina (otro procesador) cierra el programa de golpe
import cv2
import moderngl as mg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROJO = (1.0, .075, .15)


# ── curvas ─────────────────────────────────────────────────────────────────────────────────────
def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def seg(t, a, b): return cl((t - a) / (b - a)) if b > a else float(t >= b)
def suave(x): return x * x * (3 - 2 * x)
def out3(x): return 1 - (1 - x) ** 3
def out5(x): return 1 - (1 - x) ** 5
def expo(x): return 1. if x >= 1 else 1 - 2 ** (-10 * x)
def in3(x): return x ** 3
def inout(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x, s=1.7): x -= 1; return 1 + (s + 1) * x ** 3 + s * x * x
def muelle(x, f=2.6, d=5.5): return 1 - math.exp(-d * x) * math.cos(2 * math.pi * f * x * .5) if x > 0 else 0.
def mez(a, b, u): return tuple(p + (q - p) * u for p, q in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * u
_CAM = {}
def camino(t, claves):
    """Recorrido por claves [(t, (valores…))] con velocidad continua y sin rebasar (Hermite monótono): la cámara nunca da tirones."""
    if t <= claves[0][0]: return claves[0][1]
    if t >= claves[-1][0]: return claves[-1][1]
    k = tuple(claves); m = _CAM.get(k)
    if m is None:
        T = np.array([c[0] for c in claves], "f8"); V = np.array([c[1] for c in claves], "f8"); h = np.diff(T)[:, None]; d = np.diff(V, axis=0) / h; G = np.zeros_like(V)
        for i in range(1, len(T) - 1):
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; mismo = d[i - 1] * d[i] > 0
            G[i] = np.where(mismo, (w1 + w2) / np.where(mismo, w1 / np.where(mismo, d[i - 1], 1) + w2 / np.where(mismo, d[i], 1), 1), 0)
        G[0], G[-1] = d[0] * .6, d[-1] * .6; m = _CAM[k] = (T, V, G)
        if len(_CAM) > 400: _CAM.clear()
    T, V, G = m; i = int(np.searchsorted(T, t, "right")) - 1; h = T[i + 1] - T[i]; u = (t - T[i]) / h
    r = (1 + 2 * u) * (1 - u) ** 2 * V[i] + u * (1 - u) ** 2 * h * G[i] + u * u * (3 - 2 * u) * V[i + 1] + u * u * (u - 1) * h * G[i + 1]
    return tuple(float(x) for x in r)


# ── matrices (columnas, como OpenGL) ───────────────────────────────────────────────────────────
def I4(): return np.eye(4, dtype="f8")
def tras(x, y, z): m = I4(); m[:3, 3] = x, y, z; return m
def esc(x, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.])
def rot(ax, g):
    a = math.radians(g); c, s = math.cos(a), math.sin(a); m = I4()
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[ax]
    m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s
    return m
def mirar(ojo, obj, giro=0.):
    o, p = np.array(ojo, "f8"), np.array(obj, "f8"); f = p - o; f /= np.linalg.norm(f)
    up = np.array([0, 1, 0.]) if abs(f[1]) < .999 else np.array([0, 0, -1.])
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    m = I4(); m[0, :3], m[1, :3], m[2, :3] = r, u, -f; m[:3, 3] = -m[:3, :3] @ o
    return rot("z", giro) @ m
def persp(ancho_a_1, asp, n=.02, f=60.):
    """`ancho_a_1` = ancho visible a distancia 1."""
    m = np.zeros((4, 4)); m[0, 0] = 2 / ancho_a_1; m[1, 1] = 2 / ancho_a_1 * asp
    m[2, 2] = -(f + n) / (f - n); m[2, 3] = -2 * f * n / (f - n); m[3, 2] = -1
    return m


CABEZA = """#version 330
#define PI 3.14159265359
float sq(float a){return a*a;}
float sat(float a){return clamp(a,0.,1.);}
float campana(float x){return 1./(1.+x*x);}
float h1(float n){return fract(sin(n*127.1)*43758.5453);}
"""
PANT = CABEZA + """out vec2 uv;
void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);uv=p*.5+.5;gl_Position=vec4(p,.9999,1.);}"""


class Motor:
    def __init__(self, W, H, muestras=4):
        self.W, self.H, self.asp = W, H, W / H
        self.k = W / 1440.
        c = self.ctx = mg.create_standalone_context(require=330, backend="egl")
        self.ms = c.framebuffer([c.renderbuffer((W, H), 4, samples=muestras, dtype="f2")], c.depth_renderbuffer((W, H), samples=muestras))
        self.t_esc, self.f_esc = self._fb(W, H); self.t_dof, self.f_dof = self._fb(W, H)
        self.t_h1, self.f_h1 = self._fb(W // 2, H // 2); self.t_h2, self.f_h2 = self._fb(W // 2, H // 2)
        self.t_bg, self.f_bg = self._fb(W // 3, H // 3)
        self.niv = []
        w, h = W, H
        for _ in range(6):
            w, h = max(2, w // 2), max(2, h // 2); self.niv.append((self._fb(w, h), self._fb(w, h)))
        self.t_fin = c.texture((W, H), 3, dtype="f1"); self.f_fin = c.framebuffer([self.t_fin])
        rng = np.random.default_rng(6250)
        def nube():
            s = sum(cv2.resize(np.pad(rng.standard_normal((n, n)).astype("f4"), 2, mode="wrap"), None, fx=512 // n, fy=512 // n, interpolation=cv2.INTER_CUBIC)[2 * 512 // n:-2 * 512 // n, 2 * 512 // n:-2 * 512 // n] * n ** -.62 for n in (4, 8, 16, 32, 64, 128))
            return np.clip(128 + s * 95, 0, 255).astype("u1")
        d = np.dstack([nube(), nube(), nube(), rng.integers(0, 256, (512, 512), dtype="u1")])
        self.ruido = c.texture((512, 512), 4, d.tobytes()); self.ruido.repeat_x = self.ruido.repeat_y = True
        self._progs(); self._tex = {}; self.V = I4(); self.P = I4(); self.ojo = (0, 0, 2)
        self.quad = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.azar = c.buffer(rng.random((6000, 8)).astype("f4").tobytes())
        self.va_polvo = c.vertex_array(self.p_polvo, [(self.quad, "2f", "e"), (self.azar, "4f 4f/i", "a", "b")])
        self.va_chis = c.vertex_array(self.p_chis, [(self.quad, "2f", "e"), (self.azar, "4f 4f/i", "a", "b")])
        self.va_dec = c.vertex_array(self.p_dec, [(self.quad, "2f", "e")])
        self.va_lin = c.vertex_array(self.p_lin, [(self.quad, "2f", "e")])
        self.ins = c.buffer(reserve=400 * 13 * 4)
        self.va_txt = c.vertex_array(self.p_txt, [(self.quad, "2f", "e"), (self.ins, "4f 4f 4f 1f/i", "r", "u", "m", "g")])
        self.negra = c.texture((1, 1), 4, bytes([0, 0, 0, 255]))
        self.mallas = {}

    def _fb(self, w, h):
        t = self.ctx.texture((w, h), 4, dtype="f2"); t.filter = (mg.LINEAR, mg.LINEAR); t.repeat_x = t.repeat_y = False
        return t, self.ctx.framebuffer([t])

    def _pp(self, fs):
        p = self.ctx.program(vertex_shader=PANT, fragment_shader=CABEZA + "in vec2 uv;out vec4 o;\n" + fs)
        return p, self.ctx.vertex_array(p, [])

    def _progs(self):
        c = self.ctx
        # fondo: haces de luz, humo, suelo (de la skill, con cámara)
        self.bg = self._pp("""
        uniform sampler2D ruido;uniform float t,pot,hor,haz;uniform vec2 des;uniform vec3 tinte;
        void main(){
          vec2 p=(uv-.5)*vec2(1.,16./9.)+des;
          float n=texture(ruido,p*.51+t*vec2(.02,-.029)).r+texture(ruido,p*.8+t*vec2(-.017,.024)).g;
          float b=0.;
          for(int i=-2;i<=2;i++){float f=float(i);float dx=p.x-f*(.18-p.y*.074)-.14*p.y*sin(.6*t+f);
            b+=.09*campana(35.*dx)+.017*campana(125.*dx);}
          float ce=campana(3.1*p.x)*campana(3.6*(p.y-.025));
          float l=(.02+.22*ce+b*haz)*n*n;
          float y=p.y-hor;
          float s=.50*campana(34.*y)*campana(4.2*p.x)+.17*campana(10.*(y+.1))*campana(3.*p.x);
          // rejilla del suelo en perspectiva
          float z=.09/max(.002,-y);
          float gx=abs(fract(p.x*z*9.)-.5),gz=abs(fract(z*2.6+t*.35)-.5);
          float rej=(smoothstep(.5-.035*min(4.,z)-.02,.5,gx)+smoothstep(.5-.05*min(5.,z)-.02,.5,gz))*exp(-z*.52)*campana(2.*p.x);
          l=mix(s+.10*rej*(.6+.5*pot),l,smoothstep(-.09,.09,y));
          vec3 col=vec3(.011,.006,.015)+tinte*l*pot*(1.-smoothstep(.36,1.15,length(p-des)));
          o=vec4(col,40.);
        }""")
        VS = CABEZA + """in vec3 pos;in vec3 nor;in vec2 tu;in float tipo;
        uniform mat4 M,VP;uniform vec3 ojo;uniform vec4 crop;
        out vec3 w,n,loc;out vec2 u;flat out int k;out float d;
        void main(){vec4 q=M*vec4(pos,1.);w=q.xyz;n=mat3(M)*nor;loc=pos;k=int(tipo+.5);
          u=mix(crop.xy,crop.zw,tu);gl_Position=VP*q;d=gl_Position.w;}"""
        FS = CABEZA + """in vec3 w,n,loc;in vec2 u;flat in int k;in float d;out vec4 o;
        uniform sampler2D cara;uniform vec3 ojo,canto;uniform float pot,barr,alfa,espejo,suelo,luz,esp;
        uniform vec4 foco;uniform vec2 med;uniform float cris;
        void main(){
          vec3 N=normalize(n),V=normalize(ojo-w);
          float fr=pow(1.-abs(dot(N,V)),3.);
          vec3 R=reflect(-V,N);
          float ray=loc.x+.36*loc.y-barr;
          float br=campana(9.*ray)+.35*campana(95.*(ray-.108));
          float a=alfa;vec3 c;
          if(k==0){
            vec4 q=texture(cara,u);c=q.rgb*luz;
            vec2 b=med*.5-abs(loc.xy);float bo=min(b.x,b.y);
            float soft=smoothstep(.35,.9,R.y*.8+R.x*.35+.25)*(.012+.22*fr);        // caja de luz reflejada
            c+=vec3(.95,.86,.9)*soft*cris+vec3(.085,.072,.08)*br*cris;
            c+=canto*(.20*campana(bo*150.)+.025*campana(24.*bo))*pot;
            c+=vec3(1.,.10,.16)*foco.w*exp(-sq(length(loc.xy-foco.xy)/foco.z));
            c+=canto*fr*.25*pot;a*=mix(1.,q.a,step(.5,esp));
          }else{
            float s=campana((loc.z+med.y*0.+.012)*300.);
            c=vec3(.05,.032,.045)+canto*(.50+.42*s+.20*sin(9.*loc.x+1.6))*pot;
            c+=vec3(1.,.80,.79)*(.75*br+.45*fr);
          }
          if(espejo>0.){if(w.y>suelo)discard;float h=suelo-w.y;vec3 cc=c*vec3(.36,.15,.18)*exp(-3.4*h);o=vec4(cc*a,0.);return;}
          o=vec4(c*a,a);
          if(a<.004)discard;
        }"""
        self.p_pla = c.program(vertex_shader=VS, fragment_shader=FS)
        # calcomanías sobre un plano local: imagen, anillo, resplandor, cursor…
        self.p_dec = c.program(vertex_shader=CABEZA + """in vec2 e;uniform mat4 MVP;uniform vec4 caja;uniform float z;out vec2 q;
        void main(){q=e;gl_Position=MVP*vec4(caja.xy+e*caja.zw,z,1.);}""", fragment_shader=CABEZA + """in vec2 q;out vec4 o;
        uniform sampler2D cara;uniform int modo;uniform vec4 col;uniform vec4 par;uniform float asp;
        void main(){
          vec2 u=q*.5+.5;u.y=1.-u.y;
          if(modo==0){vec4 c=texture(cara,u);c.rgb=max(c.rgb-par.x,0.);o=vec4(c.rgb*col.rgb,c.a)*col.a;return;}        // imagen (alfa premultiplicada)
          float r=length(q);
          if(modo==1){ // anillo de contacto: par=(radio, grosor, …)
            float a=exp(-sq((r-par.x)/par.y))+.22*exp(-sq((r-par.x)/(par.y*5.)));o=vec4(col.rgb*a*col.a,0.);return;}
          if(modo==2){float a=exp(-sq(r*2.6))*(1.-smoothstep(.8,1.,r));o=vec4(col.rgb*a*col.a,0.);return;}
          if(modo==3){ // marco redondeado que late alrededor de un control
            vec2 s=vec2(asp,1.);vec2 d=abs(q*s)-(s-par.x-par.z);float dd=length(max(d,0.))+min(max(d.x,d.y),0.)-par.x;
            float a=exp(-sq(dd/par.y))+.15*exp(-abs(dd)/(par.y*6.));o=vec4(col.rgb*a*col.a,0.);return;}
          if(modo==4){ // arco de progreso con cola: par=(radio, grosor, ángulo de la punta, largo)
            float an=atan(q.y,q.x);float k=mod(par.z-an,2.*PI);float a=exp(-sq((r-par.x)/par.y))*exp(-k/par.w)*step(k,2.*PI*.98);
            o=vec4(col.rgb*a*col.a,0.);return;}
          if(modo==5){float a=exp(-abs(q.y)*par.x-sq(q.x*2.1))+exp(-sq(r*9.))*.6;o=vec4(col.rgb*a*col.a,0.);return;} // destello
          if(modo==6){float a=(1.-smoothstep(0.,1.,abs(q.x)))*smoothstep(-1.,-.3,q.y)*(1.-smoothstep(.1,1.,q.y));o=vec4(col.rgb*pow(a,par.x)*col.a,0.);return;} // cortina
          if(modo==7){o=vec4(0.,0.,0.,col.a*smoothstep(-1.,par.x,q.y));return;} // velo bajo los rótulos
          o=vec4(0.);
        }""")
        self.p_lin = c.program(vertex_shader=CABEZA + """in vec2 e;uniform mat4 VP;uniform vec3 a,b;uniform float g,asp;out vec2 q;
        void main(){vec4 A=VP*vec4(a,1.),B=VP*vec4(b,1.);vec2 d=normalize((B.xy/B.w-A.xy/A.w)*vec2(1.,1./asp)+1e-6);
          vec4 P=e.x<0.?A:B;q=e;vec2 n=vec2(-d.y,d.x);P.xy+=n*vec2(1.,asp)*e.y*g*2.;gl_Position=P;}""", fragment_shader=CABEZA + """in vec2 q;out vec4 o;uniform vec4 col;uniform float t;
        void main(){float a=exp(-sq(q.y*9.))+.22*exp(-abs(q.y)*5.)*(1.-abs(q.y));a*=.65+.35*sin(q.x*9.-t*30.);o=vec4(col.rgb*a*col.a+vec3(1.,.7,.7)*exp(-sq(q.y*22.))*col.a*.5,0.);}""")
        # polvo con profundidad y desenfoque
        self.p_polvo = c.program(vertex_shader=CABEZA + """in vec2 e;in vec4 a,b;uniform mat4 V,P;uniform vec3 cen,tam,vel;uniform float t,zf,ap,br;
        out vec2 q;out vec3 c;out float s;
        void main(){vec3 p=(fract(a.xyz+vel*t*(.4+b.x)+.02*sin(t*.7+a.w*20.))-.5)*tam+cen;vec4 v=V*vec4(p,1.);float d=-v.z;
          float r=.0011+.0035*b.y*b.y*b.y;float coc=clamp(abs(d-zf)/max(.05,d)*ap,0.,.05);float R=r+coc;
          float I=br*(.25+1.6*b.z*b.z)*(r*r)/(R*R)*2.2+br*.018*coc*30.*step(.9,b.w);I*=.6+.4*sin(t*(2.+5.*b.x)+a.w*40.);
          I*=smoothstep(.05,.3,d);q=e;s=clamp(coc/R,0.,1.);c=mix(vec3(1.,.09,.10),vec3(1.,.55,.42),b.w*b.w*b.w)*max(0.,I);
          v.xy+=e*R;gl_Position=P*v;}""", fragment_shader=CABEZA + """in vec2 q;in vec3 c;in float s;out vec4 o;
        void main(){float r2=dot(q,q);float a=mix(exp(-5.*r2),(1.-smoothstep(.72,1.,r2))*(.7+.5*r2),s);o=vec4(c*a,0.);}""")
        # chispas de un golpe
        self.p_chis = c.program(vertex_shader=CABEZA + """in vec2 e;in vec4 a,b;uniform mat4 V,P,M;uniform float t,vel,gra,br,dur,asp;uniform vec3 org,ele;uniform float rad;
        out vec2 q;out vec3 c;
        vec3 pos(float s){float an=a.x*2.*PI,el=acos(2.*a.y-1.);vec3 d=vec3(sin(el)*cos(an),sin(el)*sin(an),cos(el))*ele;
          float v=vel*(.25+1.5*b.x*b.x);return org+d*rad+d*v*(1.-exp(-2.6*s))/2.6-vec3(0.,gra*s*s,0.);}
        void main(){float vida=dur*(.35+.65*a.z);vec4 A=P*V*M*vec4(pos(t),1.),B=P*V*M*vec4(pos(max(0.,t-.010-.016*b.y)),1.);
          vec2 d=(A.xy/A.w-B.xy/B.w)*vec2(1.,1./asp);float L=length(d);d=L>1e-5?d/L:vec2(1.,0.);
          float g=(.0016+.0034*b.z*b.z*b.z)/max(.35,A.w)*1.6;vec4 C=e.x<0.?B:A;vec2 o2=(d*e.x*g+vec2(-d.y,d.x)*e.y*g)*vec2(1.,asp);
          C.xy+=o2*C.w;gl_Position=t<vida&&A.w>.05&&B.w>.05?C:vec4(2.,2.,2.,1.);q=e;
          float I=br*exp(-3.2*t/vida)*(.3+2.*a.w*a.w)*(.7+.3*sin(t*60.+a.w*50.));c=mix(vec3(1.,.10,.08),vec3(1.,.74,.55),b.w*b.w*exp(-1.5*t))*I;}""",
          fragment_shader=CABEZA + """in vec2 q;in vec3 c;out vec4 o;void main(){float a=exp(-3.6*q.y*q.y)*(1.-sq(max(0.,abs(q.x)-.6)/.4));o=vec4(c*a,0.);}""")
        # rótulos: cobertura (r), borde suave (g), halo (b)
        self.p_txt = c.program(vertex_shader=CABEZA + """in vec2 e;in vec4 r,u,m;in float g;uniform mat4 MVP;out vec2 t,q;out vec4 uu;flat out vec4 mm;flat out float gg;out float gx;
        void main(){vec2 p=e*r.zw;float a=m.x;p.y*=cos(a);p.x+=0.;vec2 h=vec2(abs(m.z),abs(m.w));
          vec2 ex=e*h;vec3 P=vec3(r.xy+p*1.+ex,sin(a)*e.y*r.w);gl_Position=MVP*vec4(P,1.);
          q=e*.5+.5;uu=u;vec2 k=(r.zw+h)/r.zw;t=(e*k)*.5+.5;t.y=1.-t.y;mm=m;gg=g;gx=P.x;}""", fragment_shader=CABEZA + """
        in vec2 t,q;in vec4 uu;flat in vec4 mm;flat in float gg;in float gx;out vec4 o;uniform sampler2D atl;uniform float rojo,bri,som,osc;uniform vec2 rz;uniform vec3 tin;
        vec4 lee(vec2 p){if(p.x<0.||p.y<0.||p.x>1.||p.y>1.)return vec4(0.);return texture(atl,mix(uu.xy,uu.zw,p));}
        void main(){vec4 s=vec4(0.);vec2 b=mm.zw/max(rz,1e-6);float bl=abs(b.x)+abs(b.y);
          if(bl<.002)s=lee(t);else{float az=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));for(int i=0;i<22;i++)s+=lee(t+b*((float(i)+az)/22.-.5)*.9);s/=22.;}
          float y=t.y;vec3 bl0=mix(vec3(1.10),vec3(.80,.82,.88),smoothstep(.25,.85,y));bl0+=.12*campana((y-.52)*30.);
          vec3 rj=mix(vec3(1.25,.17,.23),vec3(.98,.015,.085),smoothstep(.2,.8,y));rj+=vec3(.25,.05,.06)*campana((y-.5)*26.);
          vec3 c=mix(bl0,rj,rojo);c=mix(c,tin,step(1.5,rojo));
          float bor=sat((.93-s.g)*2.);c+=vec3(.55,.40,.42)*bor*bor*(.25+.5*(1.-y));
          c+=vec3(1.,.9,.9)*campana((gx-bri)*(.018))*.85;
          c*=osc;float A=s.r*gg;o=vec4(c*A,A+(1.-A)*som*s.b*gg);}""")
        # onda 3D: barras instanciadas
        self.p_bar = c.program(vertex_shader=CABEZA + """in vec3 pos;in vec3 nor;in vec4 i0;in vec4 i1;
        // i0=(x, z, alto, sección 0-5) i1=(corte 0-3, energía, azar, ancho)
        uniform mat4 V,P;uniform float t,scan,pul,viva,fuera;uniform vec4 sube,cen,dx,dy,kx,ky;
        out vec3 n,w,l;out vec3 emi;out float d,al;
        void main(){int c=int(i1.x+.5);int j=max(0,c-1);float s=c>0?sube[j]:0.;
          float central=step(abs(i0.y),.001);
          float ya=1.-smoothstep(scan-.02,scan+.06,i0.x);float cerca=exp(-sq((i0.x-scan)*14.));
          float h=i0.z*(.30+.70*ya)*(1.+.10*pul*i1.y+.25*cerca);
          float X=c>0?kx[j]:1.,Y=c>0?ky[j]:1.-fuera;h*=Y;
          vec3 p=pos;p.y*=h;al=h;p.xz*=vec2(i1.w*X,i1.w);
          p.x+=c>0?cen[j]+dx[j]+(i0.x-cen[j])*X:i0.x;p.z+=i0.y;p.y+=c>0?dy[j]:0.;
          vec3 base=mix(vec3(.10,.012,.03),vec3(.95,.05,.12),ya*(.35+.65*i1.y));
          base=mix(base,vec3(1.,.42,.16),step(2.5,i0.w)*step(i0.w,3.5)*ya*.35);
          vec3 hot=vec3(1.,.16,.20)*1.35;emi=mix(base,hot,s);emi*=mix(1.,.0,fuera*(c==0?1.:0.));
          emi+=vec3(1.,.55,.5)*cerca*(.8+.6*central);emi*=central>.5?1.15:.62;emi*=viva;
          w=p;n=nor;l=pos;vec4 v=V*vec4(p,1.);d=-v.z;gl_Position=P*v;}""", fragment_shader=CABEZA + """in vec3 n,w,l;in vec3 emi;in float d,al;out vec4 o;uniform vec3 ojo;uniform float niebla;
        void main(){vec3 V=normalize(ojo-w);vec3 N=normalize(n);float fr=pow(1.-abs(dot(N,V)),2.);
          float y=abs(l.y);float punta=smoothstep(.72,1.,y);
          vec3 c=emi*(.16+.55*y*y+1.25*punta)*(N.z>.5?1.:N.x!=0.?.55:1.35)+vec3(.05,.018,.028);
          c+=vec3(1.,.55,.6)*fr*.12+emi*punta*.6;c*=exp(-d*niebla);o=vec4(c,1.);}""")
        v = []
        for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)):
            n = [0., 0., 0.]; n[ax] = sg; q = []
            for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)):
                p = [0., 0., 0.]; p[ax] = .5 * sg; p[(ax + 1) % 3] = .5 * a_; p[(ax + 2) % 3] = .5 * b_; p[1] *= 2; q += p + n
            v += q
        self.vb_caja = self.ctx.buffer(np.array(v, "f4").tobytes())
        # posproceso
        self.dof = self._pp("""uniform sampler2D esc;uniform sampler2D prof;uniform float zf,ap;uniform vec2 px;
        float coc(float d){return clamp(abs(d-zf)/max(.05,d)*ap,0.,1.);}
        void main(){float d=texture(prof,uv).r;float c0=coc(d);vec3 s=texture(esc,uv).rgb;float W=1.;float R=max(c0,.06);
          for(int i=0;i<18;i++){float f=float(i);float r=sqrt((f+.5)/18.);float a=f*2.39996;vec2 of=vec2(cos(a),sin(a))*r;
            float cr=c0;vec2 p=uv+of*px*26.*max(cr,.02);float di=texture(prof,p).r;float ci=coc(di);
            float w=smoothstep(0.,.12,max(ci,c0*.35));w*=mix(1.,step(d-.05,di),.0);s+=texture(esc,p).rgb*w;W+=w;}
          o=vec4(s/W,c0);}""")
        self.mezdof = self._pp("""uniform sampler2D esc,blu;void main(){vec4 b=texture(blu,uv);vec3 a=texture(esc,uv).rgb;o=vec4(mix(a,b.rgb,smoothstep(.03,.16,b.a)),1.);}""")
        self.baja = self._pp("""uniform sampler2D s,s2;uniform vec2 px;uniform float umb,mt;void main(){vec3 c=texture(s,uv).rgb*4.;
          c+=texture(s,uv+px*vec2(1.,1.)).rgb+texture(s,uv+px*vec2(-1.,1.)).rgb+texture(s,uv+px*vec2(1.,-1.)).rgb+texture(s,uv-px).rgb;c/=8.;
          if(mt>0.)c=mix(c,texture(s2,uv).rgb,mt);                 // el rótulo solo aporta una parte del halo: siempre legible
          float l=max(c.r,max(c.g,c.b));c*=mix(1.,smoothstep(umb,umb+.55,l),step(.001,umb));o=vec4(min(c,vec3(9.)),1.);}""")
        self.subir = self._pp("""uniform sampler2D s,b;uniform vec2 px;uniform float k;void main(){vec3 c=vec3(0.);
          c+=texture(s,uv+px*vec2(-2.,0.)).rgb+texture(s,uv+px*vec2(2.,0.)).rgb+texture(s,uv+px*vec2(0.,2.)).rgb+texture(s,uv+px*vec2(0.,-2.)).rgb;
          c+=2.*(texture(s,uv+px).rgb+texture(s,uv-px).rgb+texture(s,uv+px*vec2(1.,-1.)).rgb+texture(s,uv+px*vec2(-1.,1.)).rgb);o=vec4(c/12.*k+texture(b,uv).rgb,1.);}""")
        self.fin = self._pp("""uniform sampler2D esc,hal,ruido;uniform float t,flash,ab,halo,negro,vin,zoomb;uniform vec3 cflash;uniform vec2 cen;
        void main(){vec2 d=uv-cen;vec3 c=texture(esc,uv).rgb;
          if(ab>0.){c.r=texture(esc,uv-d*ab).r;c.b=texture(esc,uv+d*ab).b;}
          if(zoomb>0.){vec3 s=vec3(0.);float az=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));for(int i=0;i<22;i++)s+=texture(esc,cen+d*(1.-zoomb*(float(i)+az)/22.)).rgb;c=mix(c,s/22.,sat(zoomb*14.));}
          c+=texture(hal,uv).rgb*halo*vec3(1.,.72,.76);
          vec2 q=(uv-.5)*vec2(1.,1.35);c*=1.-vin*smoothstep(.30,.95,length(q));
          c+=cflash*flash*(.55+1.6*exp(-sq(length(d*vec2(1.,1.78))*2.6)));
          c=mix(c,.78+.22*(1.-exp(-(c-.78)/.22)),step(.78,c));
          c+=(texture(ruido,uv*vec2(2.1,3.7)+fract(vec2(4.27,5.11)*t*7.)).a-.5)*.013;
          o=vec4(c*negro,1.);}""")

    # ── utilidades ─────────────────────────────────────────────────────────────────────────────
    @staticmethod
    def pon(p, **u):
        for k, v in u.items():
            if k in p:
                if isinstance(v, np.ndarray) and v.shape == (4, 4): p[k].write(v.T.astype("f4").tobytes())
                else: p[k].value = tuple(float(x) for x in v) if isinstance(v, (tuple, list, np.ndarray)) else v

    def textura(self, clave, img=None, mip=True):
        """Textura desde ruta o array RGB/RGBA (se guarda en caché por clave)."""
        if clave in self._tex and img is None: return self._tex[clave]
        if img is None:
            img = cv2.imread(str(clave), cv2.IMREAD_UNCHANGED)
            if img is None: raise FileNotFoundError(clave)
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2RGBA if img.shape[2] == 4 else cv2.COLOR_BGR2RGB)
        h, w, n = img.shape; tx = self._tex.get(clave)
        if n == 4: img = np.dstack([(img[..., :3].astype("u2") * img[..., 3:].astype("u2") // 255).astype("u1"), img[..., 3]])
        if tx is None or tx.size != (w, h) or tx.components != n:
            tx = self.ctx.texture((w, h), n, np.ascontiguousarray(img).tobytes(), alignment=1); tx.repeat_x = tx.repeat_y = False; self._tex[clave] = tx
        else: tx.write(np.ascontiguousarray(img).tobytes(), alignment=1)
        if mip: tx.build_mipmaps(); tx.filter = (mg.LINEAR_MIPMAP_LINEAR, mg.LINEAR); tx.anisotropy = 4.
        else: tx.filter = (mg.LINEAR, mg.LINEAR)
        return tx

    def secuencia(self, carpeta, i, n):
        """Fotograma i de una secuencia real de la app (una textura por carpeta, se actualiza)."""
        i = int(cl(i, 0, n - 1)); k = f"seq:{carpeta}"
        if getattr(self, "_seqi", {}).get(k) == i: return self._tex[k]
        im = cv2.cvtColor(cv2.imread(f"{carpeta}/{i:04d}.jpg"), cv2.COLOR_BGR2RGB)
        self.__dict__.setdefault("_seqi", {})[k] = i
        return self.textura(k, im)

    def camara(self, ojo, obj, giro=0., ancho=.62):
        """`ancho` = ancho visible a distancia 1 (campo de visión)."""
        self.ojo = tuple(ojo); self.V = mirar(ojo, obj, giro); self.P = persp(ancho, self.asp); self.VP = self.P @ self.V
        self.zf = float(np.linalg.norm(np.array(ojo) - np.array(obj)))

    def proyecta(self, p):
        q = self.VP @ np.array([*p, 1.]); return ((q[0] / q[3] * .5 + .5) * self.W, (.5 - q[1] / q[3] * .5) * self.H, q[3])

    # ── fotograma ──────────────────────────────────────────────────────────────────────────────
    def empieza(self, t, pot=1., hor=-.30, des=(0., 0.), haz=1., tinte=(1., .049, .135), fondo=None):
        c = self.ctx; self.t = t; c.disable(mg.DEPTH_TEST | mg.BLEND | mg.CULL_FACE)
        self.ruido.use(1)
        if fondo is None:
            self.f_bg.use(); p, v = self.bg; self.pon(p, ruido=1, t=t, pot=pot, hor=hor, des=des, haz=haz, tinte=tinte); v.render(vertices=3); f = self.t_bg
        else: f = fondo
        self.ms.use(); c.clear(0, 0, 0, 40., depth=1.)
        self._copia(f)
        c.enable(mg.DEPTH_TEST | mg.BLEND); self.mezcla("normal"); self.ms.depth_mask = True

    def _copia(self, tex):
        if not hasattr(self, "cop"): self.cop = self._pp("uniform sampler2D s;uniform float vol;void main(){vec2 u=vol>.5?vec2(uv.x,1.-uv.y):uv;o=vec4(texture(s,u).rgb,40.);}")
        tex.use(0); self.pon(self.cop[0], s=0, vol=1. if getattr(tex, "extra", None) == "vol" else 0.); self.cop[1].render(vertices=3)

    def mezcla(self, m):
        # la profundidad para el enfoque se lee del búfer Z; el alfa del color solo sirve para mezclar
        self.ctx.blend_func = (mg.ONE, mg.ONE_MINUS_SRC_ALPHA) if m == "normal" else (mg.ONE, mg.ONE)
        self.ms.depth_mask = m == "normal"

    def malla(self, w, h, r=.016, g=.03, b=.004):
        k = (round(w, 5), round(h, 5), r, g, b)
        if k in self.mallas: return self.mallas[k]
        def aro(d, z):
            o = []; R = r + d
            for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for i in range(9):
                    a = math.radians(a0 + i * 11.25); o.append((cx * (w / 2 - r) + math.cos(a) * R, cy * (h / 2 - r) + math.sin(a) * R, z, math.cos(a), math.sin(a)))
            return o
        A, B_, C = aro(0, 0), aro(b, -b), aro(b, -g); v = []
        def pt(p, n, k_): v.extend([p[0], p[1], p[2], *n, p[0] / w + .5, .5 - p[1] / h, k_])
        n = len(A)
        for i in range(n):
            j = (i + 1) % n
            for q in ((0, 0, 0), A[i], A[j]): pt(q, (0, 0, 1), 0)
            for a, bb, z in ((A, B_, .7), (B_, C, 0.)):
                for q in (a[i], bb[i], bb[j], a[i], bb[j], a[j]): pt(q, (q[3], q[4], z), 1)
        vb = self.ctx.buffer(np.array(v, "f4").tobytes())
        self.mallas[k] = self.ctx.vertex_array(self.p_pla, [(vb, "3f 3f 2f 1f", "pos", "nor", "tu", "tipo")])
        return self.mallas[k]

    def placa(self, tex, M, w, h, crop=(0, 0, 1, 1), pot=1., barr=9., alfa=1., luz=1., foco=(0, 0, .1, 0), suelo=None, canto=ROJO, r=.016, g=.03, cris=1., usa_alfa=False):
        va = self.malla(w, h, r, g); tex.use(0)
        u = dict(M=M, VP=self.VP, ojo=self.ojo, crop=crop, cara=0, pot=pot, barr=barr, alfa=alfa, luz=luz, foco=foco, med=(w, h), canto=canto, cris=cris, esp=1. if usa_alfa else 0., espejo=0., suelo=0.)
        if suelo is not None:
            E = tras(0, suelo, 0) @ esc(1, -1, 1) @ tras(0, -suelo, 0); self.mezcla("suma")
            self.pon(self.p_pla, **{**u, "M": E @ M, "espejo": 1., "suelo": suelo}); va.render(mg.TRIANGLES); self.mezcla("normal")
        self.pon(self.p_pla, **u); va.render(mg.TRIANGLES)

    def calca(self, M, caja, modo=0, tex=None, col=(1, 1, 1, 1), par=(0, 0, 0, 0), z=.0008, asp=1., suma=None, sobre=False):
        """Dibuja en el plano local de una placa: caja=(cx, cy, medio ancho, medio alto)."""
        (tex or self.negra).use(0); self.mezcla("suma" if (modo and suma is None) or suma else "normal"); self.ms.depth_mask = False
        self.pon(self.p_dec, MVP=self.VP @ M, caja=caja, z=z, cara=0, modo=modo, col=col, par=par, asp=asp)
        if sobre: self.ctx.disable(mg.DEPTH_TEST)
        self.va_dec.render(mg.TRIANGLE_STRIP)
        if sobre: self.ctx.enable(mg.DEPTH_TEST)
        self.mezcla("normal")

    def cartel(self, p, r, modo=2, col=(1, .1, .16, 1), par=(0, 0, 0, 0), asp=1., tex=None):
        """Lo mismo, pero siempre mirando a cámara en el punto p del mundo."""
        R = np.eye(4); R[:3, :3] = self.V[:3, :3].T; R[:3, 3] = p
        self.calca(R, (0, 0, r, r / asp), modo, tex, col, par, 0., asp)

    def barras(self, datos, **u):
        """datos: (n, 8) = x, z, alto, sección, corte, energía, azar, ancho."""
        if not hasattr(self, "va_bar"):
            self.n_bar = len(datos); self.va_bar = self.ctx.vertex_array(self.p_bar, [(self.vb_caja, "3f 3f", "pos", "nor"), (self.ctx.buffer(datos.astype("f4").tobytes()), "4f 4f/i", "i0", "i1")])
        self.pon(self.p_bar, V=self.V, P=self.P, ojo=self.ojo, t=self.t, **u); self.va_bar.render(mg.TRIANGLES, instances=self.n_bar)

    def velo(self, y1, a=.8, suave_=-.1):
        """Oscurece la parte alta (0 → y1 px de 2560) para que el rótulo se lea siempre."""
        c = self.ctx; c.blend_func = mg.ONE, mg.ONE_MINUS_SRC_ALPHA; h = y1 / 1280
        M = np.diag([1., 1., 0., 1.]); self.negra.use(0); self.pon(self.p_dec, MVP=M, caja=(0, 1 - h / 2, 1, h / 2), z=0., cara=0, modo=7, col=(0, 0, 0, a), par=(suave_, 2., 0, 0), asp=1.); self.va_dec.render(mg.TRIANGLE_STRIP)

    def linea(self, a, b, col=(1, .1, .16, 1), g=.006):
        self.mezcla("suma"); self.pon(self.p_lin, VP=self.VP, a=a, b=b, col=col, g=g, asp=self.asp, t=self.t); self.va_lin.render(mg.TRIANGLE_STRIP); self.mezcla("normal")

    def polvo(self, cen=(0, 0, 0), tam=(3, 4, 3), vel=(.01, .03, .02), n=900, br=.5, ap=.03):
        self.mezcla("suma"); self.pon(self.p_polvo, V=self.V, P=self.P, cen=cen, tam=tam, vel=vel, t=self.t, zf=self.zf, ap=ap, br=br)
        self.va_polvo.render(mg.TRIANGLE_STRIP, instances=n); self.mezcla("normal")

    def chispas(self, t, org, vel=1.2, gra=.5, br=1.6, dur=.9, n=500, ele=(1, 1, 1), rad=.0, M=None):
        if t < 0 or t > dur: return
        self.mezcla("suma"); self.pon(self.p_chis, V=self.V, P=self.P, M=I4() if M is None else M, t=t, vel=vel, gra=gra, br=br, dur=dur, org=org, ele=ele, rad=rad, asp=self.asp)
        self.va_chis.render(mg.TRIANGLE_STRIP, instances=n); self.mezcla("normal")

    def resuelve(self, ap=0.):
        """Cierra el 3D: antialias, profundidad de campo y deja listo el lienzo para los rótulos."""
        c = self.ctx
        if not hasattr(self, "prof"):
            self.prof = c.depth_texture((self.W, self.H)); self.prof.compare_func = ""; self.prof.filter = (mg.NEAREST, mg.NEAREST)
            self.f_res = c.framebuffer([self.t_esc], self.prof)
            self.lin = self._pp("uniform sampler2D z;void main(){float d=texture(z,uv).r*2.-1.;float n=.02,f=60.;o=vec4(2.*n*f/(f+n-d*(f-n)));}")
        c.copy_framebuffer(self.f_res, self.ms); c.disable(mg.DEPTH_TEST | mg.BLEND)
        if ap > 0:
            self.f_h2.use(); self.prof.use(2); self.pon(self.lin[0], z=2); self.lin[1].render(vertices=3)
            self.f_h1.use(); self.t_esc.use(0); self.t_h2.use(2)
            self.pon(self.dof[0], esc=0, prof=2, zf=self.zf, ap=ap, px=(1 / self.W * self.k, 1 / self.H * self.k)); self.dof[1].render(vertices=3)
            self.f_dof.use(); self.t_h1.use(2); self.pon(self.mezdof[0], esc=0, blu=2); self.mezdof[1].render(vertices=3); self.act = (self.t_dof, self.f_dof)
        else:
            self.f_dof.use(); self._copia(self.t_esc); self.act = (self.t_dof, self.f_dof)
        self.act[1].use(); c.enable(mg.BLEND); c.blend_func = mg.ONE, mg.ONE_MINUS_SRC_ALPHA

    def termina(self, flash=0., cflash=(1., .30, .28), ab=.0, halo=.27, negro=1., vin=.50, umb=.78, zoomb=0., cen=(.5, .5), rotulo=.22):
        c = self.ctx; c.disable(mg.DEPTH_TEST | mg.BLEND); s = self.t_esc; w, h = self.W, self.H; self.act[0].use(3)
        for i, ((a, fa), _) in enumerate(self.niv):
            fa.use(); s.use(0); self.pon(self.baja[0], s=0, px=(1 / w, 1 / h), umb=umb if i == 0 else 0., s2=3, mt=rotulo if i == 0 and self.act[0] is not self.t_esc else 0.); self.baja[1].render(vertices=3); w, h = a.size; s = a
        up = self.niv[-1][0][0]
        for i in range(len(self.niv) - 2, -1, -1):
            (a, _), (b, fb) = self.niv[i]; fb.use(); up.use(0); a.use(2); self.pon(self.subir[0], s=0, b=2, px=(1 / up.width, 1 / up.height), k=(1.05, 1.0, .95, .9, .85)[i]); self.subir[1].render(vertices=3); up = b
        self.f_fin.use(); self.act[0].use(0); up.use(2); self.ruido.use(1)
        self.pon(self.fin[0], esc=0, hal=2, ruido=1, t=self.t, flash=flash, cflash=cflash, ab=ab, halo=halo, negro=negro, vin=vin, zoomb=zoomb, cen=cen); self.fin[1].render(vertices=3)
        return self.f_fin.read(components=3, alignment=1)


class Rotulo:
    """Texto por letras: cada una con su entrada (giro, desplazamiento, desenfoque de movimiento)."""
    def __init__(self, m: Motor, fuente, texto, px, track=0.):
        self.m, self.texto = m, texto; s = max(8, int(round(px * m.k))) if px > 1 else 8; self.px = px; self.k = m.k
        f = ImageFont.truetype(str(fuente), s); asc, des = f.getmetrics(); pad = int(s * .30); H = asc + des + 2 * pad
        x = 0.; cel = []
        for i, ch in enumerate(texto):
            ad = f.getlength(texto[:i + 1]) - f.getlength(texto[:i])
            cel.append((ch, f.getlength(texto[:i + 1]) - f.getlength(ch) + i * track * s, f.getlength(ch))); x += ad + track * s
        self.ancho = (x - track * s) / m.k; an = [int(math.ceil(a)) + 2 * pad for _, _, a in cel]
        A = np.zeros((H, max(4, sum(an)), 3), "u1"); X = 0; self.u = []
        for (ch, x0, ad), w in zip(cel, an):
            im = Image.new("L", (w, H)); ImageDraw.Draw(im).text((pad, pad), ch, font=f, fill=255); a = np.asarray(im)
            A[:, X:X + w, 0] = a; A[:, X:X + w, 1] = cv2.GaussianBlur(a, (0, 0), s * .022); A[:, X:X + w, 2] = cv2.GaussianBlur(a, (0, 0), s * .085)
            self.u.append((X, w, x0 + ad / 2, ch)); X += w
        self.tx = m.ctx.texture((A.shape[1], H), 3, A.tobytes(), alignment=1); self.tx.build_mipmaps(); self.tx.filter = (mg.LINEAR_MIPMAP_LINEAR, mg.LINEAR); self.tx.repeat_x = self.tx.repeat_y = False
        self.H, self.A = H, A.shape[1]; bb = f.getbbox('H'); self.cap = pad + (bb[1] + bb[3]) / 2 - H / 2       # centra las mayúsculas en y
        self.asc = asc

    def pinta(self, cx, cy, letra=None, esc=1., rojo=0., bri=-9999., som=.0, osc=1., tin=(1, 1, 1), M=None, alfa=1.):
        """Coordenadas en px de un lienzo de 1440×2560. letra(i, n) → dict(dx, dy, giro, esc, alfa, bx, by)."""
        m, n = self.m, len(self.u); v = []; W0, H0 = 1440., 1440. / m.asp; k = 1 / self.k
        for i, (X, w, xc, ch) in enumerate(self.u):
            if ch == " ": continue
            d = letra(i, n) if letra else {}
            a = d.get("alfa", 1.) * alfa
            if a <= .002: continue
            e = esc * d.get("esc", 1.); x = cx + (xc * k - self.ancho / 2) * esc + d.get("dx", 0.); y = cy + d.get("dy", 0.) - self.cap * k * e
            v.append([x, -y, w * k / 2 * e, self.H * k / 2 * e, X / self.A, 0, (X + w) / self.A, 1, d.get("giro", 0.), 0., d.get("bx", 0.), d.get("by", 0.), a])
        if not v: return
        m.ins.write(np.array(v, "f4").tobytes()); self.tx.use(0); mundo = M is not None
        if mundo: m.mezcla("normal"); m.ms.depth_mask = False
        if M is None: M = np.array([[2 / W0, 0, 0, -1], [0, 2 / H0, 0, 1], [0, 0, .0001, 0], [0, 0, 0, 1.]])
        m.pon(m.p_txt, MVP=M, atl=0, rojo=rojo, bri=bri, som=som, osc=osc, tin=tin, rz=(max(z[2] for z in v) * 2, self.H * k * esc))
        m.va_txt.render(mg.TRIANGLE_STRIP, instances=len(v))
        if mundo: m.ms.depth_mask = True
