"""Renderiza la transición de ondas en un MP4 sin audio, listo para montaje."""
import argparse
from array import array
import math
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile


def envelope(args, count):
    """Energía de graves y señal completa, con caída de 76 ms."""
    rate = 12000
    block = rate // args.fps
    raw = sp.check_output([
        'ffmpeg', '-v', 'error', '-nostdin', '-ss', str(args.start), '-i', str(args.audio.resolve()),
        '-map', '0:a:0', '-t', str(count / args.fps), '-ar', str(rate), '-ac', '1',
        '-f', 's16le', '-'])
    pcm = array('h', raw)
    if sys.byteorder == 'big':
        pcm.byteswap()
    if not pcm or len(pcm) < (count-1)*block:
        raise SystemExit('El audio no cubre el intervalo pedido.')
    low = 0.0
    values = []
    k = 1 - math.exp(-2 * math.pi * 160 / rate)
    for n in range(count):
        energy = 0.0
        for x in pcm[n*block:(n+1)*block]:
            low += k * (x-low)
            energy += .8*low*low + .2*x*x
        values.append(math.sqrt(energy/block))
    ref = max(25.0, sorted(values)[int(.95*count)])
    decay = math.exp(-1 / (.076 * args.fps))
    prev = 0.0
    for v in values:
        prev = max(prev*decay, min(1.2, v/ref))
        yield format(prev, '.6f')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('audio', type=Path, help='WAV, M4A o MP4 con música')
    p.add_argument('output', type=Path, help='MP4 nuevo sin audio')
    p.add_argument('--start', type=float, default=0.0, help='inicio en segundos')
    p.add_argument('--duration', type=float, default=1.5, help='duración en segundos')
    p.add_argument('--fps', type=int, default=60, choices=[30, 60, 120])
    p.add_argument('--bpm', type=float, default=160.0, help='tempo de cámara')
    p.add_argument('--size', default='1080x1920', choices=['270x480','360x640','540x960','720x1280','1080x1920','1440x2560','2160x3840'])
    p.add_argument('--samples', type=int, help='submuestras temporales por fotograma, de 2 a 128')
    a = p.parse_args()
    if not a.audio.is_file() or a.output.suffix.lower() != '.mp4' or a.output.exists():
        p.error('Necesitas una entrada existente y un MP4 de salida nuevo.')
    if not (math.isfinite(a.start) and a.start >= 0 and .25 <= a.duration <= 30 and 1 <= a.bpm <= 600):
        p.error('Usa inicio ≥ 0, duración de 0.25 a 30 s y BPM de 1 a 600.')
    if a.samples is not None and not 2 <= a.samples <= 128:
        p.error('--samples debe estar entre 2 y 128')
    for exe in ['g++', 'ffmpeg']:
        if not shutil.which(exe):
            p.error(f'No se encuentra {exe} en PATH.')
    count = math.floor(a.duration*a.fps+.5)
    pulses = ' '.join(envelope(a, count))
    width = int(a.size.split('x')[0])
    samples = a.samples or (98 if width == 2160 else 48 if width == 1080 else 12)
    internal = width*2 if width <= 540 else width
    src = Path(__file__).resolve().with_name('campo.cpp')
    out = a.output.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        exe = Path(tmp)/'campo'
        result = Path(tmp)/'clip.mp4'
        sp.run(['g++','-std=c++17','-O3',f'-DWIDTH={internal}',str(src),'-o',str(exe)],check=True)
        cmd = [str(exe), str(count), str(a.fps), str(a.bpm), str(samples)]
        vf = f'scale={width}:{width*16//9}:flags=area:out_color_matrix=bt709:out_range=tv,setsar=1'
        encode = ['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24',
                  '-s',f'{internal}x{internal*16//9}','-framerate',str(a.fps),'-i','pipe:0',
                  '-an','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','15','-threads','3',
                  '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
                  '-color_trc','bt709','-movflags','+faststart',str(result)]
        with sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE) as draw:
            draw.stdin.write(pulses.encode())
            draw.stdin.close()
            try:
                sp.run(encode, stdin=draw.stdout,check=True)
            finally:
                draw.stdout.close()
            if draw.wait():
                raise SystemExit('Falló la generación del plano.')
        result.rename(out)
    print(f'{out.name} · {a.size} · {count} fotogramas a {a.fps} fps · {count/a.fps:.4f} s · sin audio')


if __name__ == '__main__':
    main()
