#!/usr/bin/env python3
"""Animación autónoma de un emblema con volumen, chispas y fractura en 3D."""
import argparse
import math
import os
from pathlib import Path
import subprocess
import shutil
import sys

os.environ.setdefault("MESA_SHADER_CACHE_DISABLE", "true")   # la caché de otra máquina (otro procesador) cierra el programa de golpe


def argumentos():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("logo", type=Path, help="PNG con fondo transparente")
    cli.add_argument("salida", type=Path, help="MP4 sin sonido o PNG para --frame")
    cli.add_argument("--size", default="1080x1920", help="Resolución vertical 9:16, p. ej. 2160x3840")
    cli.add_argument("--fps", default=60, type=int)
    tiempo = cli.add_mutually_exclusive_group()
    tiempo.add_argument("--duration", type=float, help="Segundos. Por defecto, 3")
    tiempo.add_argument("--bpm", type=float, help="Ajustar el plano a ocho pulsos del tema")
    cli.add_argument("--frame", type=int, help="Guardar solo este fotograma en PNG, contando desde 0")
    a = cli.parse_args()
    try:
        w, h = map(int, a.size.lower().split("x"))
    except ValueError:
        cli.error("Usa --size ANCHOxALTO.")
    if w < 72 or w % 2 or h % 2 or w * 16 != h * 9:
        cli.error("Usa un formato vertical 9:16 con medidas pares, desde 72x128.")
    if a.fps <= 0 or any(x is not None and (not math.isfinite(x) or x <= 0) for x in (a.bpm, a.duration)):
        cli.error("La duración, los fps y los BPM deben ser positivos.")
    seconds = 480 / a.bpm if a.bpm else (a.duration or 3.)
    n = math.floor(seconds * a.fps + .5)
    if n < 2:
        cli.error("El plano necesita al menos dos fotogramas.")
    if a.frame is not None and not 0 <= a.frame < n:
        cli.error(f"El fotograma debe estar entre 0 y {n-1}.")
    ext = ".mp4" if a.frame is None else ".png"
    if a.salida.suffix.lower() != ext:
        cli.error(f"Esta operación requiere una salida {ext}.")
    if a.salida.exists():
        cli.error("El destino ya existe. Elige otro nombre.")
    if not a.logo.is_file() or a.logo.suffix.lower() != ".png":
        cli.error("Indica un logotipo PNG que exista.")
    if a.frame is None and not shutil.which("ffmpeg"):
        cli.error("Hace falta FFmpeg con libx264 para exportar MP4.")
    return a, w, h, n


def generar(args, W, H, frames):
    import numpy as np
    import cv2 as cv
    import moderngl as mg
    from scipy.spatial import Delaunay

    cv.setNumThreads(1)
    src = cv.imread(str(args.logo), cv.IMREAD_UNCHANGED)
    if src is None or src.ndim != 3 or src.shape[2] != 4:
        sys.exit("Necesito un PNG con canal alfa y fondo transparente.")
    alpha = src[..., 3].astype(np.float32) / np.iinfo(src.dtype).max
    if alpha.min() >= .995 or alpha.max() < .01:
        sys.exit("El PNG debe tener una silueta visible sobre fondo transparente.")
    x, y, iw, ih = cv.boundingRect((alpha > 0).astype(np.uint8))
    # Conservar el aspecto y los bordes suavizados. La luz del metal sustituye el RGB.
    alpha = alpha[y:y+ih, x:x+iw].copy()
    pad = max(1, round(max(iw, ih) * .009))
    a = np.pad(alpha, pad)
    scale = min(.76 / iw, 1.12 / ih)
    logo_size = (a.shape[1] * scale, -a.shape[0] * scale)
    sigma = max(.5, max(iw, ih) / 352)
    try:
        if sys.platform.startswith("linux"):
            ctx = mg.create_standalone_context(require=330, backend="egl")
        else:
            ctx = mg.create_standalone_context(require=330)
    except Exception as error:
        sys.exit(f"Se necesita OpenGL 3.3 con contexto autónomo, EGL en Linux. {error}")
    ctx.disable(mg.DEPTH_TEST|mg.CULL_FACE)
    ctx.blend_func=mg.ONE,mg.ONE
    R=np.random.default_rng(974)
    def imgfb(w,h,dtype='f2'):
        tx=ctx.texture((w,h),4,dtype=dtype)
        tx.filter=(mg.LINEAR,mg.LINEAR)
        tx.repeat_x=tx.repeat_y=False
        return tx,ctx.framebuffer([tx])
    def tex(src,wrap=False):
        v=np.ascontiguousarray(src)
        tx=ctx.texture((v.shape[1],v.shape[0]), 1 if v.ndim==2 else v.shape[2],data=v.tobytes(),dtype="f1" if v.dtype==np.uint8 else "f4")
        tx.filter=(mg.LINEAR,mg.LINEAR)
        tx.repeat_x=tx.repeat_y=wrap
        return tx
    def satin(c,lo,hi):
        a=max(0,min(1,(c-lo)/(hi-lo)))
        return a*a*(3-2*a)
    def pulse(t,origin,p=1,rise=.015,decay=.08):
        return p*math.exp(-max(t-origin,0)/decay - max(origin-t,0)/rise)
    def beat(t): return (t+.006)%.375
    def offset(t):
        return np.array([math.cos(58*t)*.006*math.exp(-10*beat(t)),.027+math.sin(48*t)*.008*math.exp(-14*beat(t))])
    def animate(t):
        flash=pulse(t,.75,1.05,.026,.057)+pulse(t,2.52,.71,.015,.045)
        burst=pulse(t,.74,1,.038,.132)+pulse(t,2.535,1,.09,.19)
        ignition=satin(t,0,.745)
        preheat=satin(t,2.17,2.51)
        disintegrate=max(0,t-2.51)
        energy=.55+.28*math.exp(-13*beat(t))+.19*preheat+.95*burst
        return [t,flash,burst,ignition,preheat,disintegrate,energy]
    head="""#version 330
    #define PI 3.14159265359
    uniform float t,flash,burst,ignite,heat,bang,en;
    uniform vec2 o;
    float sq(float a){return a*a;}
    float sat(float a){return clamp(a,0.,1.);}
    mat2 rt(float a) {return mat2(cos(a),-sin(a),sin(a),cos(a));}
    """
    def setuni(prog,t):
        for k,v in zip("t flash burst ignite heat bang en".split(),animate(t)):
            if k in prog: prog[k].value=v
        if "o" in prog:prog["o"].value=tuple(offset(t))
    def uniform(prog,**args):
        for k,v in args.items():
            if k in prog: prog[k].value=v
    quad=head+"""
    out vec2 uv,p;
    void main(){
        uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
        p=(uv-.5)*vec2(1.,16./9.);
        gl_Position=vec4(uv*2.-1.,0.,1.);
    }"""
    def full(shader,**k):
        prog=ctx.program(vertex_shader=quad,fragment_shader=head+"""
    in vec2 uv,p;out vec4 col;
    """+shader)
        uniform(prog,**k)
        return prog,ctx.vertex_array(prog,[])
    def draw(p,t):
        setuni(p[0],t); p[1].render(mg.TRIANGLES,vertices=3)

    # Ruido periódico de varias escalas, con semilla fija.
    def fbm(rows,cols):
        cloud=np.zeros((rows,cols),dtype=np.float32)
        for k in range(2,11):
            n=2**k
            f=np.pad(R.normal(size=(n,n)).astype(np.float32),((2,2),(2,2)),mode='wrap')
            q=int(rows/n)
            cloud+=cv.resize(f,((n+4)*q,(n+4)*q),interpolation=cv.INTER_CUBIC)[2*q:-2*q,2*q:-2*q]*2**(-k*.66)
        return np.uint8(np.clip(128+97*cloud,0,255))
    noise=tex(cv.merge([fbm(1024,1024),fbm(1024,1024),fbm(1024,1024),R.integers(0,256,(1024,1024),dtype=np.uint8)]),True)
    back=full("""
    uniform sampler2D noise;
    void main(){
     vec2 d=(p-o)*rt(.13*t);float r=length(d);
     float angle=atan(d.y,d.x);
     float pulse=exp(-14.*mod(t+.002,.375));
     float z=.48-.038*t-.067*burst;
     vec2 st=d*z+vec2(-.33,.005-.071*t);
     vec3 n=texture(noise,st).rgb;
     vec3 n2=texture(noise,st*1.77+n.gr*.12+vec2(-.07*t,.08*t)).rgb;
     vec3 n3=texture(noise,st*4.11+.072*n2.gr+vec2(-.09*t,.015*t)).rgb;
     float clouds=sat(.38*n.r+.39*n2.b+.23*n3.g);
     float mist=2.3*sq(max(0.,clouds-.21))*(.92+.59*n.r);
     vec2 lightvec=normalize(d);
     float l=clamp(.65*texture(noise,lightvec*.925+.056*t).y+.5*texture(noise,lightvec*3.25+.094*t).r+.152*texture(noise,lightvec*6.2+.102*t).g,0.,1.);
     float ray=pow(l,3.)*.8;
     float aura=exp(-sq(r*2.35));
     float fog=exp(-sq(r*1.7))*(.2+.8*ignite);
     vec3 a=vec3(.003,.003,.006);
     float shaft=exp(-sq((d.x-.12*sin(t)-.27*d.y)*5.))*(.48+.38*sin(13.*(d.x-.27*d.y)));
     float edge=exp(-sq((r-.266-.04*burst)*6.));
     a+=vec3(.43,.013,.021)*(fog*(mist*.94+shaft*.1)+.52*aura*ray+.49*edge*mist)*en;
     a+=vec3(.083,.066,.081)*mist*fog;
     a+=vec3(1.,.04,.015)*(aura*ray*(.8*burst+.11*ignite)+.17*exp(-sq(r*7.))*(ignite+.40*en));
     a+=vec3(.19,.012,.02)*exp(-sq((r-.07-.38*sqrt(max(.0,t-.737)))*17.))*burst*(.07+.85*mist);
     col=vec4(a,1.);
    }""",noise=0)
    # El canal alfa se proyecta sobre una malla de triángulos con caras extruidas.
    logo=tex(np.uint8(np.clip(np.stack([a,cv.GaussianBlur(a,(0,0),sigma),cv.GaussianBlur(a,(0,0),4*sigma),np.ones_like(a)],axis=2)*255,0,255)))
    def shards():
        border=np.concatenate([np.stack([np.linspace(0,1,16),np.zeros(16)],axis=1),np.stack([np.linspace(0,1,16),np.ones(16)],axis=1)])
        seeds=np.vstack([R.uniform(size=(135,2)),np.clip(.5+R.normal(size=(106,2))*.157,0.,1.),border,border[:,::-1]])
        tri=seeds[Delaunay(seeds).simplices]
        n=len(tri)
        u=tri.reshape(-1,2)
        centers=tri.mean(axis=1).repeat(3,axis=0)
        weights=np.tile(np.eye(3),(n,1))
        rnd=R.uniform(0,1,(n,4)).repeat(3,axis=0)
        return ctx.buffer(np.array(np.hstack([u,centers,weights,rnd]),dtype='f'))
    mesh=ctx.program(vertex_shader=head+"""
    in vec2 vert,origin;in vec3 weights;in vec4 rand;
    out vec2 uv;out vec3 bary;flat out vec3 norm;flat out vec4 noise;
    uniform float zOff;
    uniform vec2 wh;
    void main(){
     vec3 p=vec3((vert-origin)*wh,zOff);
     vec3 c=vec3((origin-.5)*wh,0.);
     float delta=max(0.,bang-.044*rand.z);
     float q=delta*delta*3.1+delta*.86;
     float vx=(rand.r-.5)*9.*q,vy=(rand.g-.5)*9.*q;
     vec3 n=vec3(0.,0.,1.);
     p.xz*=rt(vx);p.yz*=rt(vy);n.xz*=rt(vx);n.yz*=rt(vy);
     c.xy+=q*(c.xy*(1.9+rand.g)+vec2(rand.b-.5,rand.a-.5)*.51)+vec2(0.,-.18*delta*delta);
     c.z+=q*(.15+rand.a*3.1);
     p+=c;
     float yaw=-.215+.337*(t-.75)-.61*exp(-max(0.,t-.75)*7.5);
     float tilt=.033+.11*sin(3.2*t+.45);
     float roll=-.049*sin(3.8*t-.2);
     p.xy*=rt(roll); p.xz*=rt(yaw); p.yz*=rt(tilt);
     n.xy*=rt(roll); n.xz*=rt(yaw); n.yz*=rt(tilt);
     float push=.52*exp(-max(0.,t-.75)*8.8)+.072*sin(3.25*t)+.022*exp(-17.*mod(t+.005,.375))-.15*heat;
     p.z+=push;
     float z=1.77-p.z;
     gl_Position=vec4((p.xy*1.77+o*z)*vec2(2.,1.125),.0,z);
     uv=vert; bary=weights; norm=n;noise=rand;
    }""",fragment_shader=head+"""
    uniform sampler2D logo,grain;
    uniform float zOff,scale;
    in vec2 uv;in vec3 bary;flat in vec3 norm;flat in vec4 noise;
    out vec4 col;
    void main(){
     vec4 m=texture(logo,uv);
     vec2 loc=uv-.5;
     float a=m.r;
     vec3 n=norm;
     float g=texture(grain,uv*vec2(.42,.51)).a;
     float line=texture(grain,uv*vec2(.038,.49)).a;
     float floor=.53-.16*loc.y+.222*cos(loc.y*17.-loc.x*4.+t*3.3)+.042*g+.035*line;
     float sweep=loc.x+.46*loc.y+.68-1.09*(t-.853);
     float shine=exp(-sq(sweep*6.))+.38*exp(-sq((sweep+.16)*20.))+.29*exp(-sq((sweep-.22)*11.));
     float horizon=.086*loc.x+loc.y+.023*cos(loc.x*6.+t*2.)+.07*sin(t*4.6);
     floor-=.34*exp(-sq((horizon+.08)*16.));
     floor+=.25*exp(-sq((horizon+.14)*45.));
     floor+=.25*exp(-sq((horizon-.26)*13.));
     float grainline=(line-.5)*.14+(g-.5)*.083;
     float hot=heat+.4*burst;
     vec3 color=vec3(1.,.98,.97)*(floor+shine*(.86+grainline)+grainline)*(.8+.20*m.a);
     color+=vec3(.15,.16,.17)*(.23+.47*sq(n.z));
     color=mix(color,vec3(1.,.10,.065),sat(.09+.68*loc.y+.58*max(heat-.44,0.)));
     float edge=sat((.87-m.g)*1.8);
     vec2 slope=vec2(dFdx(m.g),dFdy(m.g))*1140.;
     float bevel=clamp(dot(slope*scale,vec2(.71,-.68)),-1.,1.);
     color+=vec3(.84,.24,.22)*edge+vec3(.66,.48,.44)*bevel*edge;
     color+=vec3(.82,.43,.36)*exp(-sq((sweep+.04)*15.))*edge;
     color+=vec3(1.,.028,.03)*(.59*hot+.13*en);
     color+=vec3(.37,.28,.26)*burst;
     if(zOff<0.){color=vec3(.77,.028,.017)*(.48+.43*cos(zOff*422.))+vec3(.06,.046,.053);}
     float seam=min(min(bary.x/fwidth(bary.x),bary.y/fwidth(bary.y)),bary.z/fwidth(bary.z));
     float frag=sat(heat*4.-3.+bang*11.);
     float inter=exp(-sq(seam*1.08/scale));
     float crack=inter*frag*sat(2.7*noise.a-.98)*(1.-smoothstep(.0,.6,length(loc)+.2-.75*heat));
     vec3 light=normalize(vec3(.39,.66,.9));
     float refl=dot(light,n);
     float fres=pow(max(0.,1.-abs(n.z)),1.44);
     float glint=exp(-sq((refl-.29)*22.))+.57*exp(-sq((refl+.8)*14.));
        float reflBand=sin(refl*5.2+uv.x*.83-uv.y*1.5+t*2.);
        glint+=exp(-sq((reflBand-.38)*16.))*.81;
     if(zOff>=0.){
        color*=1.-.88*frag*inter;
        color=mix(color,color*(.17+.77*sq(reflBand)+.4*fres),sat(bang*19.));
        color+=sat(bang*13.)*vec3(1.,.84,.76)*glint;
        vec3 glass=vec3(.68,.037,.036)*(.51*fres+.61*glint+.14*noise.r)+vec3(.64,.55,.61)*(.46*glint+1.05*fres*glint);
        color=mix(glass,color,a);
        color+=vec3(1.,.13,.089)*(.87+glint*2.35+fres)*crack;
        float opacity=a+(1.-a)*max(crack,sat(bang*7.)*(.25+.64*noise.g));
        vec3 raw=color*opacity;
        raw+=vec3(.36,.012,.007)*(.6+.22*en)*(m.g-a*.47)*.76;
        col=vec4(raw,opacity);
     }else col=vec4(color*a,a);
    }""")
    geo=ctx.vertex_array(mesh,[(shards(),"2f 2f 3f 4f","vert","origin","weights","rand")])
    uniform(mesh,logo=1,grain=0,scale=W/1080.,wh=logo_size)
    # Chispas con desenfoque de movimiento según la profundidad.
    noise.use(0);logo.use(1)
    spark=ctx.program(vertex_shader=head+"""
    in vec2 corner;
    in vec2 start,stop;in float radius,blur; in vec3 tint;
    out vec3 local;flat out vec3 hue;flat out float def;
    void main(){
     vec2 d=stop-start;
     float len=max(.00001,length(d));d/=len;
     float r=radius;
     vec2 at=(start+stop)*.5+(len*.5+r)*corner.x*d+vec2(-d.y,d.x)*r*corner.y;
     gl_Position=vec4((at+o)*vec2(2.,1.125),0.,1.);local=vec3(corner.x*(.5*len/r+1.),corner.y,len*.5/r);hue=tint;def=blur;
    }""",fragment_shader=head+"""
    in vec3 local;flat in vec3 hue;flat in float def;out vec4 col;
    void main(){
     float x=max(0.,abs(local.x)-local.z);
     float fall=x*x+local.y*local.y;
     float depth=mix(exp(-4.8*fall),(.75+.4*fall)*(1.-smoothstep(.51,1.,fall)),def);
     float k=abs(local.x)/(local.z+1.);
     col=vec4(hue*(.83+k*.3)*depth,0.);
    }""")
    corners=ctx.buffer(np.float32([[-1,-1],[1,-1],[-1,1],[1,1]]))
    item=ctx.buffer(reserve=16000*9*4)
    dots=ctx.vertex_array(spark,[(corners,"2f","corner"),(item,"2f 2f 1f 1f 3f/i","start","stop","radius","blur","tint")])
    def seeds(n):return R.uniform(0,1,(14,n))
    base=seeds(1700);rush=seeds(900);ring=seeds(2100);debris=seeds(766);debris2=seeds(970)
    def particle(t,front=False):
        a=animate(t); setuni(spark,t)
        groups=[]
        def add(x,y,dx,dy,r,blur,rgba):
            b=np.column_stack([x,y,x+dx,y+dy,r,np.broadcast_to(blur,np.shape(x)),rgba])
            b=b[(abs(b[:,0])<1.6)&(abs(b[:,1])<1.7)&(b[:,6]>.008)]
            groups.append(b)
        def radial(r,angle,length,w,defoc,mag,hot,white=0):
            c=np.cos(angle);s=np.sin(angle)
            rgb=np.column_stack([mag,mag*(.028+.5*hot+white),mag*(.017+.22*hot+white)])
            add(r*c,r*s,length*c,length*s,w,defoc,rgb)
        if not front:
            h,d,z,q,r,u,b,v,m,j,x,y,f,e=base
            layer=np.mod((z+(t*.13+.11*a[3])*(.4+.62*q)),1.0)
            dist=.15+(1-layer)*1.95
            pos=1.5/dist
            ang=h*math.tau+t*.013
            radius=.665*pos*np.sqrt(d)
            coc=np.clip(abs(pos-1.)**1.15*.21,0.,1.)
            w=(.00044+.00212*r**3+.0017*coc)*pos
            mag=(.14+.88*j**4)*(.55+.45*np.cos(5.77*t+36*b))*np.sin(layer*math.pi)**.64*(.44+a[6]*.5)*(.35+.65*a[3])
            radial(radius,ang,.00031*pos*pos,w,coc,mag,x**4,y**9*.62)
            # Trazas luminosas que convergen en el centro.
            if t<.79:
                h,d,z,q,r,u,b,v,m,j,x,y,f,e=rush
                start=(u*.83-.53)-.16*e
                age=np.clip((t-start)/(.486+.09*z),0.,1.)
                rad=(1.-age**1.63)*(.85+.72*x)+.017
                thick=(.00115+.0033*h**4)*(.96+.61*rad)
                power=(.05+(.64+2.42*j**4)*np.sin(age*np.pi)**.28)*(.32+.68*satin(t,0,.14))*(1-satin(t,.68,.776))
                power*=np.where((t>start)&(age<1.),1,0)
                tail=(.011+.29*r**3)*(.38+age**.4)+np.zeros_like(rad)
                radial(rad,q*math.tau,tail,thick,.12,power,x**6)
                # Destellos circulares alrededor del logotipo.
                h,d,z,q,r,u,b,v,m,j,x,y,f,e=ring
                rev=np.floor(h*3)
                phase=4.5*t*math.pi-h*2*math.pi
                rad=(.295+.1*(1.-satin(t,.30,.71))+.006*np.sin(phase*3+t*12)+.025*(q-.5)*d)
                alpha=np.exp(-np.mod((h*3),1.)*7.)*satin(t,.155,.48)*(1.-satin(t,.64,.78))
                alpha=alpha*(.36+.92*r)*(.92+.36*np.sin(t*7.+rev*1.1))
                delta=.012+.12*u**3
                add(rad*np.cos(phase),rad*np.sin(phase),rad*(np.cos(phase-delta)-np.cos(phase)),rad*(np.sin(phase-delta)-np.sin(phase)),.00131+.0028*b,0,np.column_stack([alpha,alpha*.068,alpha*.025]))
        for (birth,se) in [(.745,debris),(2.493,debris2)]:
            h,d,z,q,r,u,b,v,m,j,x,y,f,e=se
            age=t-birth+.01-d*.087
            if t<birth-.01 or t>birth+1.7:continue
            side=(q>.882)
            turn=h*math.tau+.12*age*(x-.5)
            vel=(.67+2.9*u**3)*(.55+(birth>1))
            rad=.018+v*.255+(.051+vel)*np.maximum(0,(1.-np.exp(-2.87*age)))/2.87
            depth=1./np.maximum(.17,(1.23-.67*age*z-.15*side))
            angvel=x-.5
            a1=np.cos(turn);a2=np.sin(turn)
            speed=(vel*np.exp(-2.87*age))*depth
            impulse=np.exp(-np.maximum(age,0.)*(2.08+3.46*b))
            intensity=(.91+2.12*m**2)*impulse*(.46+.54*np.sin(6.*f+age*7.)**2)
            intensity*=np.where((age>0.)&(side==front),1.,0.)
            coc=np.clip((depth-1.)*1.7,0.,.86)
            width=(.00124+(.00253+.0034*side)*j**2)*depth
            yy=.11*age**2*depth
            shutter=(.005+.025*e)
            tint=np.column_stack([intensity,intensity*(.076+.42*m**2),intensity*(.023+.19*m**2)])
            add(rad*depth*a1,rad*depth*a2-yy,shutter*(speed*a1-rad*a2*angvel),shutter*(speed*a2+rad*a1*angvel-.22*age),width,coc,tint)
        if front:
            h,d,z,q,r,u,b,v,m,j,x,y,f,e=base[:,:122]
            # Partículas desenfocadas delante del emblema.
            phase=(q-.5)*math.tau+t*.07
            rad=.23+.8*z+t*.079*u
            alpha=(.026+.084*r)*np.sin((t*.5+.76*x)*math.pi)**2
            radial(rad,phase,.000011,.004+.026*v**3,.96,alpha,x**8)
        if not groups: return
        elements=np.ascontiguousarray(np.concatenate(groups,axis=0),dtype=np.float32)
        if len(elements):
            ctx.enable(mg.BLEND);ctx.blend_func=mg.ONE,mg.ONE
            item.write(elements)
            dots.render(mode=mg.TRIANGLE_STRIP,vertices=4,instances=len(elements))
            ctx.disable(mg.BLEND)

    # Bloom de cuatro escalas, destellos anamórficos y compresión de altas luces.
    down=full("""
    uniform sampler2D prev;
    uniform vec2 dp;
    void main(){
     vec3 g=texture(prev,uv+dp).rgb+texture(prev,uv-dp).rgb+texture(prev,uv+vec2(dp.x,-dp.y)).rgb+texture(prev,uv+vec2(-dp.x,dp.y)).rgb;
     col=vec4(g*.25,1.);
    }""",prev=2)
    blurr=full("""
    uniform sampler2D prev;
    uniform vec2 dp;
    void main(){
     vec3 c=texture(prev,uv).rgb*.227027;
     c+=.316216*(texture(prev,uv+dp*1.384615).rgb+texture(prev,uv-dp*1.384615).rgb);
     c+=.070270*(texture(prev,uv+dp*3.230769).rgb+texture(prev,uv-dp*3.230769).rgb);
     col=vec4(c,1.);
    }""",prev=2)
    composite=full("""
    uniform sampler2D bg,noise,b0,b1,b2,b3;
    uniform vec3 flareA,flareB;
    uniform float endFlash;
    vec3 flare(vec3 pos){
     vec2 v=p-o-pos.xy;
     float r=length(v);
     float core=.0011/(r+.00032)+2.4*exp(-sq(r*130.));
     float streak=exp(-abs(v.y)*680.-sq(v.x*3.4))+.28*exp(-abs(v.y)*134.-sq(v.x*3.3));
     float ray=exp(-abs((rt(.58)*v).x)*582.-sq(v.y*14.))+exp(-abs((rt(.12)*v).x)*739.-sq(v.y*22.));
     float halo=exp(-sq(r*17.));
     return pos.z*(vec3(1.,.55,.47)*core+vec3(1.,.031,.02)*(halo*.76+streak*1.25+.42*ray));
    }
    void main(){
     vec2 d=p-o;
     float r=length(d);
     float kick=exp(-17.*mod(t+.002,.375));
     vec3 top=texture(bg,uv).rgb;
     float shift=.0016*burst+.0042*bang;
     top.r=texture(bg,uv+shift*d).r;
     top.b=texture(bg,uv-shift*d).b;
     if(bang>0.){
       vec3 speed=vec3(0.);
       float width=(.003+.013*smoothstep(.002,.31,bang))*min(1.,r*3.5);
       for(int i=-3;i<=3;i++){
         speed+=texture(bg,uv+vec2(1.,.5625)*d*float(i)*width/3.).rgb;
       }
       top=mix(top,speed/7.,smoothstep(.0,.13,bang)*.71);
     }
     vec3 g0=texture(b0,uv).rgb;
     vec3 g1=texture(b1,uv).rgb;
     vec3 g2=texture(b2,uv).rgb;
     vec3 g3=texture(b3,uv).rgb;
     vec3 color=top+vec3(.246,.125,.11)*g0+vec3(.37,.105,.093)*g1+vec3(.29,.076,.062)*g2+vec3(.28,.044,.044)*g3;
     color+=flare(flareA)+flare(flareB);
     float waveR=.19+max(0.,t-.7)*1.62;
     color+=vec3(1.,.053,.03)*.64*exp(-sq((r-waveR)*63.))*burst*(1.-smoothstep(.75,1.29,t))*(.12+texture(noise,d*.46).r);
     color+=flash*vec3(1.,.21,.17)*(.5+2.75*exp(-sq(3.2*r)));
     color+=flash*flash*vec3(.86,.95,1.)*1.5*exp(-sq(2.95*r));
     color+=vec3(.96,.036,.018)*(.47+kick)*exp(-sq(r*15.))*(1.-ignite);
     color*=1.-.33*sq(sat(r*1.06));
     color+=texture(noise,uv*vec2(1.09,1.966)+vec2(4.27,5.111)*t).a*.015-.006;
     color+=(vec3(1.,.049,.02)*2.65*endFlash+vec3(9.,6.,5.)*sq(sq(endFlash)))*(.66+1.83*exp(-sq(r*2.7)));
     color=max(color,vec3(.0))*mix(.09,1.,smoothstep(-.009,.095,t));
     vec3 outc=mix(color,1.-exp(-color*1.45),smoothstep(vec3(.225),vec3(.98),color));
     col=vec4(outc,1.);
    }""",bg=1,noise=0,b0=3,b1=4,b2=5,b3=6)
    canvas,screen=imgfb(W,H); result,finished=imgfb(W,H,'f1')
    levels=[(imgfb(W//s,H//s),imgfb(W//s,H//s)) for s in [3,9,24,55]]
    def glass(t):
        if t<.737:return
        ctx.enable(mg.BLEND);ctx.blend_func=mg.ONE,mg.ONE_MINUS_SRC_ALPHA
        logo.use(1); setuni(mesh,t)
        for z in [-.016,-.011,-.006,-.003,0.]:
            mesh['zOff'].value=z;geo.render(mg.TRIANGLES)
        ctx.disable(mg.BLEND)
    def render(frame):
        # Reloj continuo del plano original. Evaluar cada instante a los fps de salida.
        t=3.0*frame/frames
        screen.use();draw(back,t);particle(t);glass(t);particle(t,True)
        cur=canvas
        for i,((a,aa),(b,bb)) in enumerate(levels):
            aa.use();cur.use(2)
            uniform(down[0],dp=(.25/a.width,.25/a.height));draw(down,t)
            bb.use();a.use(2)
            uniform(blurr[0],dp=(1./a.width,0));draw(blurr,t)
            aa.use();b.use(2)
            uniform(blurr[0],dp=(0,1./b.height));draw(blurr,t)
            cur=a;a.use(3+i)
        finished.use(); canvas.use(1)
        if t<.84: A=(0.,0.,.36+.97*pulse(t,.375)+2.7*pulse(t,.75)+.26*satin(t,0,.75))
        elif t<1.34:A=(-.248+.05*(t-1.11),.168,1.14*pulse(t,1.125,rise=.092,decay=.175))
        elif t<1.68:A=(-.026,.156,1.18*pulse(t,1.47,rise=.075,decay=.105))
        elif t<2.1:A=(.274,-.193,.93*pulse(t,1.875,rise=.11,decay=.125))
        else:A=(0.,0.,.21*pulse(t,2.25)+1.9*pulse(t,2.53)+.89*satin(t,2.7,3.))
        B=(0.,.124,.18*pulse(t,1.5)+.19*pulse(t,.759)+.4*pulse(t,2.5))
        uniform(composite[0],flareA=A,flareB=B,endFlash=(satin(t,2.83,2.975)**2.1 if t<2.975 else .79))
        draw(composite,t)
        return finished.read(components=3,alignment=1)


    args.salida.parent.mkdir(parents=True, exist_ok=True)
    if args.frame is not None:
        rgb = np.frombuffer(render(args.frame), np.uint8).reshape((H, W, 3))
        ok, encoded = cv.imencode(".png", rgb[::-1, :, ::-1])
        if not ok:
            sys.exit("Error al codificar el fotograma.")
        with args.salida.open("xb") as file:
            file.write(encoded)
    else:
        cmd = ["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(args.fps), "-i", "-", "-an", "-vf",
               "vflip,scale=in_range=full:out_range=tv:out_color_matrix=bt709,setsar=1",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
               "-threads", "2", "-g", str(2 * args.fps), "-colorspace", "bt709",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart",
               str(args.salida.resolve())]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for i in range(frames):
                proc.stdin.write(render(i))
                if i % args.fps == 0:
                    print(f"{i}/{frames}", flush=True)
            proc.stdin.close()
            if proc.wait():
                sys.exit("FFmpeg no pudo terminar el vídeo.")
        print(f"{frames} fotogramas · {frames / args.fps:.4f} s · {W}×{H} · {args.fps} fps")


if __name__ == "__main__":
    generar(*argumentos())
