# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""The opening film, cut together: the shots in order, how one goes into the next, and the sound.

Run from the repository root: python art/film/film.py --game          (the game's two copies, in game/public/film/)
                          or: python art/film/film.py <out.mp4> [--words]
Needs opencv, numpy and ffmpeg. Reads art/film/shots/, the title theme (art/music/title.flac) and the game's own sounds (game/public/audio/); --words draws the
opening line into the picture (the game writes it itself, so it can be read in any language).
"""
import pathlib
import subprocess
import sys
import tempfile

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
AUDIO = HERE.parents[1] / 'game' / 'public' / 'audio'
W, H, FPS, R = 1920, 1080, 24, 44100
LINE = ('\u201cDad says the sky was blue when he was little.', 'I drew it blue anyway.\u201d')
# shot, when it starts, how long it is seen, how long it takes to come in over the one before (0: a straight cut), how much slower than shot
CUT = [('1-the-last-day', 0.0, 6.8, 0, 1.35), ('2-the-last-ships', 6.3, 5.0, .5, 1), ('3-looking-back', 10.8, 6.0, .5, 1), ('4-arrival', 15.9, 7.0, .9, 1), ('5-the-altars-wake', 22.5, 5.0, .4, 1),
       ('6a-run', 27.5, 3.6, 0, 1), ('6b-the-ship-breaks', 31.1, 5.0, 0, 1), ('7-falling', 36.1, 6.0, 0, 1), ('8-the-first-step', 43.8, 6.9, 0, 1)]
IMPACT, END = 42.1, 50.7
WAKE = [22.5 + v for v in (.45, 1.15, 1.85, 2.55)]           # the altars, as in calm_shots.py


class Shot:
    """A video read forward, its last picture held for as long as it is needed."""
    def __init__(self, name, slower):
        path = HERE / 'shots' / f'{name}.mp4'
        if slower != 1:                                      # in-between pictures are worked out, so the slower movement stays smooth
            to = pathlib.Path(tempfile.mkdtemp()) / 'slow.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(path), '-vf', f'setpts={slower}*PTS,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1', '-crf', '12', str(to)], check=True); path = to
        self.v, self.at, self.f = cv2.VideoCapture(str(path)), -1, None

    def get(self, i):
        while self.at < i:
            ok, f = self.v.read()
            if not ok: break
            self.f, self.at = f, self.at + 1
        return self.f.astype(np.float32)


def words(t):
    """The opening line, as a light to add over the picture."""
    from PIL import Image, ImageDraw, ImageFont
    k = np.clip((t - 1.3) / .9, 0, 1) * np.clip((6.0 - t) / .7, 0, 1)
    if k <= 0: return None, 0
    if not hasattr(words, 'm'):
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype('C:/Windows/Fonts/georgiai.ttf', 44)
        for n, s in enumerate(LINE): d.text((W / 2, 905 + n * 62), s, fill=255, font=f, anchor='mm')
        m = np.array(im).astype(np.float32) / 255; words.m = m[..., None]; words.s = np.clip(cv2.GaussianBlur(m, (0, 0), 9) * 2.6, 0, .8)[..., None]
    return k, 1


def picture(out, sound, with_words):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(sound), '-c:v', 'libx264', '-crf', '20', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', '-metadata', 'title=Beyound-U - Opening film', '-metadata', 'artist=Gokulan Krishnamoorthy', str(out)], stdin=subprocess.PIPE)
    open_shots = {}
    for i in range(round(END * FPS)):
        t, im = i / FPS, np.zeros((H, W, 3), np.float32)
        for name, start, length, over, slower in CUT:
            if start <= t < start + length:
                s = open_shots.setdefault(name, None) or Shot(name, slower); open_shots[name] = s
                k = min(1, (t - start + 1 / FPS) / over) if over else 1
                im = im * (1 - k) + s.get(int(round((t - start) * FPS))) * k
            elif t >= start + length and open_shots.get(name): open_shots[name] = None
        im *= np.clip(t / 1.4, 0, 1) * np.clip((END - t) / .9, 0, 1)
        if t >= 43.8: im *= np.clip((t - 43.8) / 1.5, 0, 1)
        flash = np.clip((t - (IMPACT - .22)) / .2, 0, 1) if t < IMPACT else np.exp(-(t - IMPACT) * 7)
        if flash > .01: im = im * (1 - flash) + np.array([215, 238, 255], np.float32) * flash
        if with_words:
            k, on = words(t)
            if on: im = im * (1 - words.s * k) * (1 - words.m * k) + np.array([222, 238, 251], np.float32) * words.m * k
        p.stdin.write(np.clip(im, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()


# ---- the sound
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def band(x, lo=0, hi=0):
    f = np.fft.rfftfreq(len(x), 1 / R); k = np.ones(len(f))
    if lo: k = k / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: k = k / (1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * k[:, None], len(x), axis=0)


def speed(x, rate):
    p = np.arange(0, len(x) - 1, rate); n = np.arange(len(x)); return np.stack([np.interp(p, n, x[:, c]) for c in (0, 1)], 1)


def shape(n, points):
    """How loud, over time: (second, level) pairs joined by straight lines."""
    t, v = zip(*points); return np.interp(np.arange(n) / R, t, v)[:, None]


def sound(to):
    n = int(END * R); mix = np.zeros((n, 2)); rng = np.random.default_rng(5); sfx = lambda name: load(AUDIO / 'sfx' / f'{name}.m4a')
    def put(x, at, vol=1.0, rate=1.0, lo=0, hi=0, fade=0.0, until=None):
        x = speed(x, rate) if rate != 1 else x.copy()
        if until: x = x[:int((until - at) * R)]
        if lo or hi: x = band(x, lo, hi)
        if fade: f = min(len(x), int(fade * R)); x[-f:] *= np.linspace(1, 0, f)[:, None]
        a = int(at * R); e = min(n, a + len(x)); mix[a:e] += x[:e - a] * vol
    def air(a, b, lo, hi, points, gust=.35):
        m = int((b - a) * R); x = band(rng.normal(0, 1, (m, 2)), lo, hi); x /= np.abs(x).max()
        g = np.interp(np.arange(m) / R, np.arange(0, (b - a) + 1, .7), 1 - gust * rng.random(len(np.arange(0, (b - a) + 1, .7))))[:, None]
        mix[int(a * R):int(a * R) + m] += x * g * shape(m, points)
    boom, rocket, jump = sfx('boom_1'), sfx('rocket_1'), sfx('jump_1')
    # music, the title theme. Its melody alone under the farewell; from the launch one unbroken run, hushed while Earth is left behind,
    # whole as the new worlds come into view, and torn off by the disaster. Then the melody alone once more, for the drawing in the sand
    theme = load(HERE.parent / 'music' / 'title.flac')
    def music(since, at, until, points):                     # the theme from its second `since` on, heard from `at` to `until`
        x = theme[int(since * R):int((since + until - at) * R)]; a = int(at * R); x = x[:n - a]; mix[a:a + len(x)] += x * shape(len(x), points)
    music(0, .3, 6.3, [(0, 1.1), (5.7, 1.1), (6, 0)])
    music(38, 6.3, 27.5, [(0, 0), (.35, .95), (4.5, .95), (6, .85), (9.5, .7), (15.8, .7), (16.6, .5), (21.12, .5), (21.2, 0)])
    music(0, 44.3, END, [(0, 1.25), (6.4, 1.25)])
    # 1 the sea floor, 2 the launch
    air(0, 11.6, 180, 700, [(0, 0), (1.5, .12), (6, .14), (8.5, .34), (10.6, .3), (11.6, 0)])
    put(rocket, 6.35, .95, .82, fade=1.2, until=11.4); put(rocket, 6.6, 1.15, .55, fade=1.5, until=11.7); put(boom, 6.3, .5, .6)
    # 3 inside the ship, 4 the ship goes by
    air(10.9, 17.2, 35, 130, [(0, 0), (.8, .30), (5, .30), (6.3, 0)], .1); put(sfx('use_1'), 12.2, .10, .8, hi=1500)
    air(16.0, 23.2, 40, 170, [(0, 0), (1.5, .30), (5, .42), (7.2, 0)], .15); put(jump, 16.6, .30, .5, hi=900, fade=2.5)
    # 5 the altars: each a blow and a tone, four tones that make one chord
    for at, note, pan in zip(WAKE, (146.83, 220.0, 293.66, 349.23), (.25, .42, .58, .75)):
        put(boom, at, .62, .85 + .1 * WAKE.index(at), fade=1.2); m = int(4.6 * R); t = np.arange(m) / R
        tone = sum(np.sin(2 * np.pi * note * h * t + h) * np.exp(-t * (.55 + .35 * h)) / h ** 1.4 for h in (1, 2, 3, 5)) * np.minimum(1, t / .012) * .11
        x = np.stack([tone * (1 - pan) * 1.6, tone * pan * 1.6], 1); x *= shape(m, [(0, 1), (max(.1, 27.3 - at), 1), (27.5 - at, 0)]); put(x, at)
    # 6a the run: alarm, fire, boots
    for k in np.arange(27.5, 31.0, .62):
        m = int(.5 * R); t = np.arange(m) / R; f = np.where(t < .22, 660, 520); x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / R)) * np.minimum(1, (.5 - t) / .06) * .085; put(band(np.stack([x, x], 1), 250, 2600), k)
    air(27.5, 31.1, 60, 900, [(0, .30), (2, .5), (3.6, .85)], .3); put(boom, 27.5, .9, 1.1); put(boom, 29.7, .8, 1.35)
    for j, k in enumerate(np.arange(27.62, 31.0, .285)): put(sfx(f'step_ash_{1 + j % 3}'), k, 1.1, .8); put(sfx('built_1'), k, .16, 1.5)
    put(sfx('harvest_metal_1'), 28.3, .7, .6); put(sfx('scrapjaw_1'), 29.0, .5, .8)
    # 6b in space it is far off and deep
    put(boom, 31.1, 1.5, .55, hi=700); put(boom, 32.5, 1.3, .7, hi=900); put(sfx('scrapjaw_1'), 31.8, .4, .5, hi=900); put(rocket, 31.3, .35, .9, hi=600, fade=2); air(31.1, 36.2, 35, 160, [(0, .6), (2, .42), (5.1, .2)], .2)
    # 7 the fall, louder and louder, then nothing
    air(36.1, IMPACT, 50, 1500, [(0, .7), (3, 1.1), (5.6, 1.7), (6.0, 1.7)], .25); air(36.1, IMPACT, 900, 4500, [(0, .10), (5.8, .42), (6.0, .42)], .4); put(rocket, 36.1, 1.2, .7, until=IMPACT); put(rocket, 38.2, 1.5, .62, until=IMPACT)
    for k in np.arange(36.3, 42.0, .31): put(sfx(f'harvest_metal_{1 + int(k * 10) % 3}'), k + rng.random() * .1, .10 + .05 * (k - 36), .8 + rng.random() * .5)
    gate = int(IMPACT * R); mix[gate:int(43.0 * R)] *= np.exp(-np.arange(int(43.0 * R) - gate) / R * 40)[:, None]
    put(boom, IMPACT - .02, 2.0, .7, fade=1.7, until=44.0); put(sfx('emerge_1'), IMPACT, 1.0, .8, fade=1.2, until=44.0)
    m = int(3.4 * R); t = np.arange(m) / R; ring = np.sin(2 * np.pi * 3150 * t) * np.minimum(1, t / .4) * np.exp(-t * 1.1) * .022; put(np.stack([ring, ring], 1), 42.5)
    # 8 the desert: wind, a fire further off, sand running off paper
    air(43.4, END, 200, 620, [(0, 0), (1.6, .17), (6, .17), (END - 43.4, 0)]); put(sfx('step_verdant_1'), 45.1, .8, 1.2); put(sfx('step_earth_1'), 45.9, .6, .7); put(sfx('dig_1'), 46.3, .22, 1.5, lo=600, fade=.9)
    for k in np.arange(44.4, 50.2, .23):
        if rng.random() < .6: c = rng.normal(0, 1, (int(.012 * R), 2)) * np.exp(-np.arange(int(.012 * R)) / R * 420)[:, None]; put(band(c, 900), k + rng.random() * .2, .05 + .05 * rng.random())
    mix *= np.clip((END - np.arange(n) / R) / .8, 0, 1)[:, None]
    level = np.abs(mix).max(1); slow = cv2.GaussianBlur(cv2.dilate(level.astype(np.float32).reshape(-1, 1), np.ones((441, 1), np.uint8)), (1, 2205), 0).ravel()[:, None]
    mix = mix * np.minimum(1, .86 / np.maximum(slow, 1e-6)); mix = np.tanh(mix * 1.02) * .95
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', str(to)], input=mix.astype(np.float32).tobytes(), check=True)


if __name__ == '__main__':
    wav = pathlib.Path(tempfile.mkdtemp()) / 'film.wav'
    sound(wav)
    if '--sound' in sys.argv: pathlib.Path(sys.argv[1]).write_bytes(wav.read_bytes())
    elif '--game' in sys.argv:
        whole, to = wav.with_name('film.mp4'), HERE.parents[1] / 'game' / 'public' / 'film'; to.mkdir(exist_ok=True)
        picture(whole, wav, False)
        tags = ['-metadata', 'title=Beyound-U - Opening film', '-metadata', 'artist=Gokulan Krishnamoorthy', '-metadata', 'copyright=(c) 2026 Gokulan Krishnamoorthy - Beyound-U - CC BY-NC 4.0 (LICENSE-ASSETS.md) - keep the credit (see NOTICE)']
        for name, height, crf in (('opening', 1080, 25), ('opening-small', 720, 26)):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(whole), '-vf', f'scale=-2:{height}:flags=lanczos', '-c:v', 'libx264', '-profile:v', 'high', '-crf', str(crf), '-preset', 'slower', '-pix_fmt', 'yuv420p', '-g', '48', '-c:a', 'aac', '-b:a', '160k',
                            '-movflags', '+faststart', *tags, str(to / f'{name}.mp4')], check=True); print(name, (to / f'{name}.mp4').stat().st_size // 1024, 'KB')
    else: picture(sys.argv[1], wav, '--words' in sys.argv)
