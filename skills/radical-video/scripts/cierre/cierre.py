"""Cierre vertical animado con texto y emblema suministrados por el usuario."""
import argparse
from fractions import Fraction
from pathlib import Path
import struct
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

LANCZOS = Image.Resampling.LANCZOS


def mask_text(text, font_path, w, h, secondary=False):
    if not text.strip() or len(text) > 100 or any(ord(c) < 32 for c in text):
        raise ValueError("Cada texto debe ocupar una sola línea de hasta 100 caracteres.")
    f = ImageFont.truetype(str(font_path), 300)
    try:
        axes = f.get_variation_axes()
    except OSError:
        axes = []
    if axes:
        desired = {b'Weight': 670 if secondary else 866, b'Width': 100 if secondary else 119}
        f.set_variation_by_axes([max(a['minimum'], min(a['maximum'],
                                 desired.get(a['name'], a['default']))) for a in axes])
    left, top, right, bottom = f.getbbox(text)
    im = Image.new("L", (right-left, bottom-top))
    ImageDraw.Draw(im).text((-left, -top), text, font=f, fill=255)
    if im.getbbox() is None:
        raise ValueError("Texto vacío o ilegible en la fuente elegida.")
    im = im.crop(im.getbbox())
    k = min(w/im.width, h/im.height)
    if im.height*k < h*.64:
        raise ValueError(f"Acorta «{text}» o usa una fuente más estrecha para que se lea en móvil.")
    return im.resize((round(im.width*k), round(im.height*k)), LANCZOS)


def generate_assets(folder, args, scale):
    rng = np.random.default_rng(535)

    def save(name, data):
        # Los canales de color ya están premultiplicados y contienen brillo
        # fuera de la máscara. Filtrar cada canal como dato independiente.
        if data is None:
            data = np.zeros((1, 1, 4), dtype=np.uint8)
        elif scale != 1:
            h, w, _ = data.shape
            size = max(2, round(w*scale)), max(2, round(h*scale))
            data = np.stack([np.asarray(Image.fromarray(c).resize(size, LANCZOS))
                             for c in data.transpose(2, 0, 1)], axis=2)
        with (folder / (name+'.raw')).open('wb') as out:
            out.write(struct.pack('=ii', data.shape[1], data.shape[0]))
            data.tofile(out)

    def layer(name, mask, stops, glow=.25, letters=None, bevel=0):
        if mask is None:
            save(name, None)
            return
        w, h = mask.size
        pad = 192 if name == 'emblem' else 120
        a = np.asarray(mask, np.float32) / 255
        gradient = np.stack([np.interp(np.linspace(0, 1, h),
                              [p[0] for p in stops], [p[1][k] for p in stops])
                             for k in range(3)], axis=1).astype('f')
        color = np.broadcast_to(gradient[:, None, :], (h, w, 3)).copy()
        if bevel:
            edge = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.3)), np.float32)
            color += bevel * np.gradient(edge, axis=0)[:, :, None]
            color += rng.normal(0, 1.65, (h, w, 1)).astype('f')
        if letters is not None:
            x, y = (w-letters.width)//2, (h-letters.height)//2
            ink = np.asarray(letters, np.float32)[:, :, None]/255
            patch = color[y:y+letters.height, x:x+letters.width]
            patch[:] = patch*(1-ink) + np.array([9, 3, 7])*ink
        if name == 'platform':
            color[:, :196] = color[:, -196:] = (255, 25, 43)
        alpha = np.pad(a, pad)
        padded = Image.fromarray((alpha*255).astype('uint8'))
        bloom = sum(weight * np.asarray(padded.filter(ImageFilter.GaussianBlur(radius)),
                    np.float32)/255 for radius, weight in [(3,.52), (15,.29), (61,.27)])
        rgb = np.pad(color*a[:, :, None], ((pad, pad), (pad, pad), (0, 0)))
        rgb += (bloom*glow*(1-alpha**.3))[:, :, None]*np.array([192, 8, 24])
        save(name, np.clip(np.dstack((rgb, alpha*255)), 0, 255).astype('uint8'))

    with Image.open(args.logo) as image:
        a = image.convert('RGBA').getchannel('A')
        if image.format != 'PNG' or not a.getbbox() or a.getextrema()[0] == 255:
            raise ValueError("Usa un PNG de emblema visible con fondo transparente.")
        a = a.crop(a.getbbox())
    k = min(620/a.width, 480/a.height)
    logo = a.resize((max(2, round(a.width*k)), max(2, round(a.height*k))), LANCZOS)
    red = [(0,(255,77,87)),(.51,(255,25,48)),(.54,(246,9,38)),(.88,(221,2,33)),(1,(255,38,53))]
    white = [(0,(255,255,255)),(.53,(219,218,230)),(.55,(206,205,216)),(1,(250,246,249))]
    plain = [(0,(255,247,249)),(1,(222,215,223))]
    layer('emblem', logo, red, glow=2.2, bevel=1.35)
    layer('rad', mask_text(args.top, args.font, 1690, 266), white, glow=.52, bevel=1.1)
    layer('kri', mask_text(args.bottom, args.font, 1690, 266), red, glow=1.02, bevel=1.3)
    body = args.body_font or args.font
    platform = None
    if args.platform:
        text = mask_text(args.platform, body, 1150, 66, True)
        platform = Image.new('L', (text.width+490, 70))
        platform.paste(text, (245,(70-text.height)//2))
        d = ImageDraw.Draw(platform)
        for i in range(180):
            for x in (i, platform.width-1-i):
                d.line((x,33,x,36), fill=round(255*i/180))
    layer('platform', platform, plain)
    shape = letters = None
    if args.cta:
        letters = mask_text(args.cta, args.font, 1160, 100)
        shape = Image.new('L', (1390,187))
        ImageDraw.Draw(shape).polygon([(51,0), (1390,0), (1354,163), (1325,187),
                                       (0,187), (31,26)], fill=255)
    layer('offer', shape, [(0,(255,71,81)),(1,(248,21,44))], .87, letters)
    url = mask_text(args.url, body, 1610, 101, True) if args.url else None
    layer('url', url, plain, .19)
    noise = sum(np.asarray(Image.fromarray(rng.standard_normal((n,n)).astype('f')).resize(
                (1024,1024), Image.Resampling.BICUBIC))*n**-.51 for n in (6,12,24,48,96,192,384))
    np.clip(125 + noise*60, 0, 255).astype('uint8').tofile(folder / 'noise.raw')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logo', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--font', type=Path, required=True)
    parser.add_argument('--body-font', type=Path)
    parser.add_argument('--top', required=True)
    parser.add_argument('--bottom', required=True)
    for option in ('platform', 'cta', 'url'):
        parser.add_argument('--'+option)
    parser.add_argument('--duration', default=Fraction('2.5'), type=Fraction)
    parser.add_argument('--fps', type=int, default=60)
    parser.add_argument('--size', default='2160x3840')
    args = parser.parse_args()
    w, h = map(int, args.size.lower().split('x'))
    if w < 90 or w > 2160 or w%2 or 16*w != 9*h:
        parser.error('Usa dimensiones 9:16 pares entre 90x160 y 2160x3840.')
    count = args.duration*args.fps
    if count.denominator != 1 or count < 2 or not (1 <= args.fps <= 240):
        parser.error('La duración debe equivaler a un número entero de fotogramas, al menos dos.')
    if args.output.exists() or args.output.suffix.lower() != '.mp4':
        parser.error('Especifica un archivo MP4 nuevo.')
    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(dir=args.output.resolve().parent) as tmp:
        folder = Path(tmp)
        generate_assets(folder, args, w/2160)
        binary = folder / 'escena'
        sp.run(['g++', '-std=c++17', '-O3', '-DANCHO='+str(w), str(root/'escena.cpp'),
                '-o', str(binary)], check=True)
        video = folder / 'video.mp4'
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', f'{w}x{h}', '-framerate', str(args.fps), '-i', 'pipe:0', '-an',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-c:v', 'libx264', '-crf', '15', '-preset', 'veryfast', '-threads', '3',
               '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709',
               '-movflags', '+faststart', str(video)]
        with sp.Popen([str(binary), str(count)], cwd=folder, stdout=sp.PIPE) as render:
            try:
                sp.run(cmd, check=True, stdin=render.stdout)
            finally:
                render.stdout.close()
            if render.wait():
                raise RuntimeError("Falló la generación de los fotogramas.")
        video.rename(args.output)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError, RuntimeError) as exc:
        raise SystemExit(f'Error en el cierre. {exc}')
