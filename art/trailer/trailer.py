# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""The trailer, cut together: a minute of the opening film and of the game itself, on the title theme's beat (one a second).

Run from the repository root: python art/trailer/trailer.py <folder of recorded shots> <out.mp4>
The shots are folders of numbered pictures, made by art/trailer/record.mjs. Needs opencv, numpy, pillow and ffmpeg.
"""
import pathlib
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'film'))
from film import AUDIO, R, band, load, shape, speed      # noqa: E402  (the film's own sound tools)

W, H, FPS, END = 1920, 1080, 30, 60.0
IMPACT = 12.2
# from the opening film: shot, when it starts, how long, how long it takes to come in, the second of the shot it starts on
FILM = [('1-the-last-day', 0.0, 4.4, 0, 0.0), ('2-the-last-ships', 4.0, 4.0, .4, 0.2), ('6b-the-ship-breaks', 8.0, 2.0, 0, 0.5), ('7-falling', 10.0, 2.6, 0, 2.9)]
# from the game: shot, when it starts, how long, the second of the recording it starts on, how much faster than played
GAME = [('wake', 13, 4, 0, 1), ('run', 17, 2, .4, 1), ('harvest', 19, 2, 0, 1), ('calder', 21, 2, 1.4, 1), ('ysolde', 23, 2, .1, 1), ('vohl', 25, 2, .2, 1), ('night', 27, 2, 1.2, 1),
        ('colony', 29, 2, .4, 1), ('rover', 31, 2, .4, 1), ('above', 33, 2, .4, 1), ('colossus', 35, 2, 2.0, 1), ('wyrm', 37, 2, 2.75, 1), ('flight', 39, 2, .4, 1), ('flight', 41, 2, 7.9, 1),
        ('dying', 43, 2, .1, 1), ('alive', 45, 7.0, 0, 2)]
WORDS = [('EARTH IS DYING', .9, 3.7), ('YOU LEFT ON ONE OF THE LAST SHIPS', 4.5, 7.7), ('NOW SURVIVE', 14.0, 16.8), ('EXPLORE FIVE WORLDS', 21.15, 26.8), ('BUILD A COLONY', 29.15, 34.8),
         ('FACE THE WARDENS', 35.15, 38.8), ('FLY BETWEEN THE STARS', 39.15, 42.8), ('BRING EARTH BACK', 43.3, 47.6)]
CARD = 51.4                                                   # the last card comes in over Earth alive
DARK = np.array([14, 8, 7], np.float32)                       # blue, green, red: the logo's own background


def face(size, weight='SemiLight'):
    f = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', size); f.set_variation_by_name(weight); return f


def line(text, size, track, y, warm=True, weight='SemiLight'):
    """Spaced capitals as (colour, how solid, shade behind): white going to amber, like the logo."""
    f = face(size, weight); widths = [f.getlength(c) + track for c in text]; x = (W - sum(widths) + track) / 2
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for c, w in zip(text, widths): d.text((x, y), c, fill=255, font=f, anchor='ls'); x += w
    a = np.array(im).astype(np.float32)[..., None] / 255; k = np.clip((np.arange(H) - (y - size * .74)) / (size * .74), 0, 1)[:, None, None]
    col = np.broadcast_to(np.array([240, 248, 255], np.float32) * (1 - k) + np.array([70, 178, 255] if warm else [240, 248, 255], np.float32) * k, (H, W, 3))
    shade = np.clip(cv2.GaussianBlur(a[..., 0], (0, 0), 22) * 2.6, 0, .62)[..., None]
    return col, a, shade


def over(im, art, k):
    col, a, shade = art; return im * (1 - shade * k) * (1 - a * k) + col * a * k


class Film:
    def __init__(self, name, since):
        to = pathlib.Path(tempfile.mkdtemp()) / 'f.mp4'      # 24 pictures a second to 30, the ones between worked out
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(since), '-i', str(HERE.parent / 'film' / 'shots' / f'{name}.mp4'), '-t', '4.6', '-vf', f'minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1', '-an', '-crf', '12', str(to)], check=True)
        self.v, self.at, self.f = cv2.VideoCapture(str(to)), -1, None

    def get(self, i):
        while self.at < i:
            ok, f = self.v.read()
            if not ok: break
            self.f, self.at = f, self.at + 1
        return self.f.astype(np.float32)


def picture(shots, out, wav):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(wav), '-c:v', 'libx264', '-profile:v', 'high', '-crf', '20', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-metadata', 'title=Beyound-U - Trailer', '-metadata', 'artist=Gokulan Krishnamoorthy',
                          '-metadata', 'copyright=(c) 2026 Gokulan Krishnamoorthy - Beyound-U - CC BY-NC 4.0 (LICENSE-ASSETS.md) - keep this credit', str(out)], stdin=subprocess.PIPE)
    films = [(Film(n, s), at, long, come) for n, at, long, come, s in FILM]
    numbers = {n: sorted(int(f.stem) for f in (shots / n).glob('*.jpg')) for n in {g[0] for g in GAME}}
    words = [(line(t, 64, 15, 872), a, b) for t, a, b in WORDS]; footage = line('IN-GAME FOOTAGE', 21, 4, 1030, False)
    logo = cv2.resize(cv2.imread(str(HERE.parent / 'logo' / 'logo-wide.png')), (1380, 477), interpolation=cv2.INTER_AREA).astype(np.float32)
    card = np.broadcast_to(DARK, (H, W, 3)).copy(); y, x = 190, (W - 1380) // 2; edge = np.minimum(1, np.minimum(np.minimum(np.arange(477), np.arange(477)[::-1])[:, None], np.minimum(np.arange(1380), np.arange(1380)[::-1])[None]) / 50)[..., None]
    card[y:y + 477, x:x + 1380] = card[y:y + 477, x:x + 1380] * (1 - edge) + logo * edge
    ends = [(line('PLAY FREE IN YOUR BROWSER', 54, 12, 780), 52.9), (line('krishgokul.itch.io/beyound-u', 40, 3, 856, False, 'Regular'), 53.5), (line('A GAME BY GOKULAN KRISHNAMOORTHY', 25, 6, 965, False), 54.6)]
    for i in range(round(END * FPS)):
        t, im = i / FPS, np.zeros((H, W, 3), np.float32)
        for v, at, long, come in films:
            if at <= t < at + long: k = min(1, (t - at + 1 / FPS) / come) if come else 1; im = im * (1 - k) + v.get(int(round((t - at) * FPS))) * k
        for name, at, long, since, fast in GAME:
            if at <= t < at + long:
                want = round((since + (t - at) * fast) * FPS); have = numbers[name]; j = have[min(len(have) - 1, int(np.searchsorted(have, want)))]
                im = cv2.imread(str(shots / name / f'{j:04d}.jpg')).astype(np.float32)
        if t < 1: im *= t
        flash = np.clip((t - (IMPACT - .2)) / .18, 0, 1) if t < IMPACT else np.exp(-(t - IMPACT) * 9) * (t < 13)
        if t >= IMPACT and t < 13: im *= 0
        if flash > .01: im = im * (1 - flash) + np.array([215, 238, 255], np.float32) * flash
        if 13 <= t < 14: im *= np.clip((t - 13) / .7, 0, 1)
        for art, a, b in words:
            k = np.clip((t - a) / .35, 0, 1) * np.clip((b - t) / .35, 0, 1)
            if k > 0: im = over(im, art, k)
        k = np.clip((t - 13.8) / .5, 0, 1) * np.clip((17 - t) / .5, 0, 1) * .8
        if k > 0: im = over(im, footage, k)
        if t >= CARD:
            k = np.clip((t - CARD) / 1.1, 0, 1); k = k * k * (3 - 2 * k); im = im * (1 - k) + card * k
            for art, a in ends:
                q = np.clip((t - a) / .6, 0, 1)
                if q > 0: im = over(im, art, q)
        im *= np.clip((END - t) / .8, 0, 1)
        p.stdin.write(np.clip(im, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()


def sound(to):
    n = int(END * R); mix = np.zeros((n, 2)); rng = np.random.default_rng(5); sfx = lambda name: load(AUDIO / 'sfx' / f'{name}.m4a')
    def put(x, at, vol=1.0, rate=1.0, lo=0, hi=0, fade=0.0, until=None):
        x = speed(x, rate) if rate != 1 else x.copy()
        if until: x = x[:int((until - at) * R)]
        if lo or hi: x = band(x, lo, hi)
        if fade: f = min(len(x), int(fade * R)); x[-f:] *= np.linspace(1, 0, f)[:, None]
        a = int(at * R); e = min(n, a + len(x)); mix[a:e] += x[:e - a] * vol
    def air(a, b, lo, hi, points):
        m = int((b - a) * R); x = band(rng.normal(0, 1, (m, 2)), lo, hi); mix[int(a * R):int(a * R) + m] += x / np.abs(x).max() * shape(m, points)
    # the title theme: its melody under the story, torn off at the crash, then on from its 40th second so that it opens out as the worlds begin
    theme = load(HERE.parent / 'music' / 'title.flac')
    a = theme[:int(IMPACT * R)]; mix[:len(a)] += a * shape(len(a), [(0, 1.15), (9.5, 1.15), (12, .7), (12.2, 0)])
    b = theme[int(40 * R):int((40 + END - 13) * R)]; mix[int(13 * R):int(13 * R) + len(b)] += b * shape(len(b), [(0, .75), (8, .95), (40, .95), (45, 1.15), (47, 0)])
    boom, rocket = sfx('boom_1'), sfx('rocket_1')
    air(0, 8.2, 180, 700, [(0, 0), (1.5, .10), (5, .20), (8.2, 0)]); put(rocket, 4.2, .8, .7, fade=1.4, until=8.2); put(boom, 4.15, .4, .6)
    put(boom, 8.0, 1.2, .6, hi=800); put(boom, 8.9, 1.0, .75, hi=900); air(8, 10, 35, 160, [(0, .5), (2, .25)])
    air(10, IMPACT, 50, 1500, [(0, .5), (2.2, 1.35)]); put(rocket, 10.0, 1.0, .7, until=IMPACT); gate = int(IMPACT * R); mix[gate:int(13 * R)] *= np.exp(-np.arange(int(13 * R) - gate) / R * 30)[:, None]
    put(boom, IMPACT - .02, 1.7, .7, fade=1.2, until=13.9); put(sfx('emerge_1'), IMPACT, .8, .8, fade=.9, until=13.6); air(12.8, 17, 200, 620, [(0, 0), (.8, .16), (3.4, .16), (4.2, 0)])
    for at, until, kind, gap in ((17, 19, 'ember', .21), (21, 23, 'verdant', .21), (23, 25, 'frost', .21), (25, 27, 'ash', .21)):
        for j, k in enumerate(np.arange(at + .05, until, gap)): put(sfx(f'step_{kind}_{1 + j % 3}'), k, .34)
    put(sfx('harvest_plant_1'), 20.23, .9); put(sfx('roar_1'), 27.0, .55, 1.15, fade=.4, until=28.2); put(sfx('lunge_1'), 27.1, .5)
    for k in (27.35, 27.8, 28.35): put(sfx('shot_1'), k, .55)
    put(sfx('built_1'), 29.2, .4); put(sfx('drive_1'), 31.0, .8, fade=.3, until=33.0); put(sfx('built_1'), 33.15, .3, 1.15)
    put(sfx('roar_1'), 35.05, .8, .62, fade=.6, until=36.9); put(boom, 35.72, 1.0, .8, fade=.8, until=37); put(sfx('shot_2'), 36.3, .4); put(sfx('shot_2'), 35.35, .4)
    put(sfx('emerge_1'), 37.3, 1.1, .75); put(sfx('roar_1'), 37.6, .8, .8, fade=.5, until=39); put(boom, 37.35, .7, .9, fade=.6, until=38.8)
    put(rocket, 39.1, 1.1, .85, fade=.4, until=41.1); put(sfx('jump_1'), 41.2, .8, .8, fade=.5, until=43.0); air(43, 45.2, 200, 620, [(0, 0), (.2, .22), (1.8, .22), (2.2, 0)])
    for at, notes in ((45.15, (146.83,)), (46.0, (146.83, 220.0)), (47.5, (146.83, 220.0, 293.66)), (49.0, (146.83, 220.0, 293.66, 349.23))):      # the Engine's four stages, one more tone each time
        put(boom, at, .5, .9, fade=.8, until=at + 2); m = int(3.2 * R); s = np.arange(m) / R
        x = sum(np.sin(2 * np.pi * f * h * s) * np.exp(-s * (.8 + .4 * h)) / h ** 1.5 for f in notes for h in (1, 2, 3)) * np.minimum(1, s / .01) * .055; put(np.stack([x, x], 1), at)
    mix *= np.clip((END - np.arange(n) / R) / 1.2, 0, 1)[:, None]
    level = np.abs(mix).max(1); slow = cv2.GaussianBlur(cv2.dilate(level.astype(np.float32).reshape(-1, 1), np.ones((441, 1), np.uint8)), (1, 2205), 0).ravel()[:, None]
    mix = np.tanh(mix * np.minimum(1, .86 / np.maximum(slow, 1e-6)) * 1.02) * .95
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', str(to)], input=mix.astype(np.float32).tobytes(), check=True)


if __name__ == '__main__':
    wav = pathlib.Path(tempfile.mkdtemp()) / 'trailer.wav'
    sound(wav); picture(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), wav)
    print(sys.argv[2], pathlib.Path(sys.argv[2]).stat().st_size // 1024 // 1024, 'MB')
