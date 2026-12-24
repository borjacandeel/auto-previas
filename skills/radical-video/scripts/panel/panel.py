#!/usr/bin/env python3
"""Plano vertical de un panel rígido en perspectiva, del conjunto a un detalle."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

os.environ.setdefault("MESA_SHADER_CACHE_DISABLE", "true")   # la caché de otra máquina (otro procesador) cierra el programa de golpe

import moderngl as gl
import numpy as np
from PIL import Image, ImageOps

STUDIO = """#version 330
out vec2 st;
void main(){
    vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
    st=vec2(p.x,p.y*16./9.)*.5;
    gl_Position=vec4(p,.999,1.);
}"""
ATMOSPHERE = """#version 330
in vec2 st;
out vec4 frag;
uniform sampler2D noiseMap;
uniform float time, power;
float bell(float x){return 1./(1.+x*x);}
void main(){
    vec2 p=st;
    float x=p.x,y=p.y;
    float noise=texture(noiseMap,p*.51+time*vec2(.02,-.029)).r;
    noise+=texture(noiseMap,p*.8+time*vec2(-.017,.024)).r;
    float beams=0.;
    for(int i=-2;i<=2;i++){
        float f=float(i);
        float dx=x-f*(.18-y*.074)-.14*y*sin(.6*time+f);
        beams+=.09*bell(35.*dx)+.017*bell(125.*dx);
    }
    float center=bell(3.1*x)*bell(3.6*(y-.025));
    float light=(.025+.24*center+beams)*noise*noise;
    float floorLight=.54*bell(32.*(y+.32))*bell(5.*x);
    float base=.17*bell(10.*(y+.42))*bell(3.*x);
    light=mix(base+floorLight,light,smoothstep(-.4,-.23,y));
    float vignette=1.-smoothstep(.32,1.08,length(p));
    vec3 col=vec3(.014,.007,.019)+vec3(1.,.049,.135)*light*power*vignette;
    frag=vec4(col,1.);
}"""

VERTEX = """#version 330
in vec3 pos;
in float material;
uniform mat3 R;
uniform vec3 focus;
uniform float zcam,height,mirror;
out vec3 local;
flat out int kind;
void main(){
    local=pos;
    kind=int(material);
    vec3 q=pos;
    if(mirror>0.) q.y=-height-.084-q.y;
    vec3 p=R*(q-focus);
    float d=zcam-p.z;
    gl_Position=vec4(p.xy*vec2(3.2,1.8),d*.99-.016,d);
}"""
GLASS = """#version 330
in vec3 local;
flat in int kind;
uniform sampler2D face;
uniform float height,phase,power,mirror;
out vec4 frag;
float glow(float x){return 1./(1.+x*x);}
void main(){
    vec2 uv=vec2(.5+local.x,.5-local.y/height);
    float ray=local.x+.36*local.y-(phase*1.78-.91);
    float glint=glow(9.*ray);
    vec3 red=vec3(1.,.06,.12);
    float edge=min(.5-abs(local.x),height*.5-abs(local.y));
    vec3 col;
    if(kind==0){
        col=texture(face,uv).rgb;
        col+=vec3(.14,.125,.139)*(glint+.35*glow(95.*(ray-.108)));
        col+=red*(.18*glow(edge*140.)+.024*glow(22.*edge))*power;
    }else if(kind==1){
        col=vec3(.096,.061,.084)+red*(.42+.26*sin(9.*local.x+1.6))*power;
        col+=vec3(1.,.78,.76)*(.85*glint+.09*glow(140.*(local.z+.002)));
    }else{
        float strip=glow((local.z+.022)*480.);
        float dark=.026+.06*glow((local.z+.01)*136.);
        col=vec3(dark)+red*(.65*strip+.08*glow(49.*(local.z+.019)))*power;
        col+=glint*vec3(.39,.21,.23);
    }
    if(mirror>0.)col*=vec3(.31,.115,.139)*exp(-6.*max(0.,height*.5+local.y));
    frag=vec4(col,1.);
}"""


def slab(ctx, program, h):
    # Tres contornos a diferentes profundidades forman el bisel y el canto.
    def ring(r,z):
        return [(x*(.5+r),y*(.5*h+r),z) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    face=ring(0,0)
    bevel=ring(.005,-.006)
    back=ring(.005,-.052)
    triangles=[]
    def quad(a,b,c,d,k):
        triangles.extend([(*v,k) for v in (a,b,c,a,c,d)])
    quad(*face,0)
    for k,(a,b) in enumerate([(face,bevel),(bevel,back)],1):
        for i in range(4):
            quad(a[i-1],a[i],b[i],b[i-1],k)
    vbo=ctx.buffer(np.asarray(triangles,'f4').tobytes())
    return ctx.vertex_array(program,[(vbo,'3f 1f','pos','material')])


def rotation(pitch,yaw,roll):
    a,b,c=np.radians([pitch,yaw,roll])
    ca,cb,cc=np.cos([a,b,c])
    sa,sb,sc=np.sin([a,b,c])
    return (np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]]) @
            np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]]) @
            np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])).T.astype('f4')


def animate(a, w, h, count, frames, pipe):
    with Image.open(a.image) as image:
        if image.format not in ('PNG','JPEG'):
            raise ValueError('Usa un PNG o JPEG rectangular.')
        image=ImageOps.exif_transpose(image).convert('RGBA')
        if image.getchannel('A').getextrema()[0] < 255:
            raise ValueError('Coloca la interfaz sobre una base opaca antes de animarla.')
        image=image.convert('RGB')
    aspect=image.height/image.width
    ctx=gl.create_standalone_context(require=330, **({'backend':'egl'} if sys.platform=='linux' else {}))
    canvas=ctx.simple_framebuffer((w,h),components=3)
    canvas.use()
    bg=ctx.program(vertex_shader=STUDIO,fragment_shader=ATMOSPHERE)
    env=ctx.vertex_array(bg,[])
    material=ctx.program(vertex_shader=VERTEX,fragment_shader=GLASS)
    obj=slab(ctx,material,aspect)
    texture=ctx.texture(image.size,3,image.tobytes())
    texture.repeat_x=texture.repeat_y=False
    texture.build_mipmaps()
    texture.anisotropy=min(8.,ctx.max_anisotropy)
    texture.use(0)
    material['face']=0
    material['height']=aspect
    rng=np.random.default_rng(6250)
    noise=sum(np.asarray(Image.fromarray(rng.standard_normal((n,n)).astype('f')).resize(
        (1024,1024),Image.Resampling.BICUBIC))*n**-.53 for n in [7,14,28,56,112,224])
    grain=ctx.texture((1024,1024),1,np.clip(128+noise*57,0,255).astype('u1').tobytes())
    grain.use(1)
    bg['noiseMap']=1
    x,y=a.focus
    for i,frame in enumerate(frames):
        u=i/(count-1)
        v=max(0.,min(1.,(u-.21)/.76))
        q=v*v*(3.-2.*v)
        kick=float(frame.get('kick',0))
        power=.87+.33*kick+.42*min(.65,float(frame.get('rms',0)))
        bg['power']=material['power']=power
        bg['time']=i/a.fps+a.start
        canvas.clear()
        ctx.disable(gl.DEPTH_TEST)
        env.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        angle=math.sin(math.pi*u)
        material['R'].write(rotation(-22+12*q-11*angle,-19+29*q+12*angle,6-8*q-7*angle).tobytes())
        material['focus']=(q*(x-.5),q*(.5-y)*aspect,0.)
        full=max(1.37,.91*aspect)
        material['zcam']=1.6*full*(a.zoom*full)**(-q)*(1.-.013*kick-.045*angle)
        material['phase']=u
        ctx.enable(gl.BLEND)
        ctx.blend_func=gl.ONE,gl.ONE
        material['mirror']=1.
        obj.render()
        ctx.disable(gl.BLEND)
        material['mirror']=0.
        obj.render()
        pipe.write(canvas.read(components=3,alignment=1))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--size',default='1080x1920')
    p.add_argument('--fps',type=int,default=60)
    p.add_argument('--duration',type=float,default=3.)
    p.add_argument('--focus',nargs=2,type=float,default=(.5,.5))
    p.add_argument('--zoom',type=float,default=3.5)
    p.add_argument('--clock',type=Path)
    p.add_argument('--start',type=float,default=0.)
    a=p.parse_args()
    w,h=map(int,a.size.lower().split('x'))
    if w<90 or w%2 or w*16!=h*9 or not 1<=a.fps<=240 or not 0<a.duration<=120:
        p.error('Usa dimensiones 9:16 pares, de 1 a 240 fps y hasta 120 s.')
    if not all(0<=x<=1 for x in a.focus) or not 1<=a.zoom<=10 or a.start<0:
        p.error('Revisa el punto de enfoque, el aumento (1–10) y el inicio.')
    if not a.image.is_file() or a.out.exists() or a.out.suffix.lower()!='.mp4':
        p.error('Se requiere una imagen local y un MP4 nuevo.')
    count=math.floor(a.duration*a.fps+.5)
    if count<2:
        p.error('La duración debe cubrir al menos dos imágenes.')
    frames=[{}]*count
    if a.clock:
        clock=json.loads(a.clock.read_text(encoding='utf-8'))
        start=math.floor(a.start*a.fps+.5)
        frames=clock['frames'][start:start+count]
        if len(frames)!=count or clock['fps']!=a.fps:
            p.error('El reloj debe cubrir el plano y tener los mismos fps.')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.resolve().parent) as tmp:
        result=Path(tmp)/'panel.mp4'
        cmd=['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24',
             '-s',f'{w}x{h}','-framerate',str(a.fps),'-i','pipe:0','-an',
             '-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p',
             '-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-colorspace','bt709',
             '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(result)]
        with sp.Popen(cmd,stdin=sp.PIPE) as encoder:
            animate(a,w,h,count,frames,encoder.stdin)
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('Error de codificación.')
        result.rename(a.out)
    print(f'{a.out} · {count} fotogramas · {w}×{h} · {a.fps} fps · sin audio')


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,RuntimeError,KeyError,gl.Error) as e:
        sys.exit(f'Error de render. {e}')
