# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""The opening film's three calm shots, moved from their storyboard pictures: 3 looking back, 4 arrival, 5 the altars wake.

Run from the repository root: python art/film/calm_shots.py [3 4 5]
Needs opencv, numpy and ffmpeg. Reads art/film/storyboard/, writes art/film/shots/<shot>.mp4 (1920 x 1080, 24 frames a second, no sound).
Each picture is taken apart into what is near and what is far, what is left behind is filled in, and the parts move on their own.
Places below are pixels of the 1672 x 941 pictures.
"""
import pathlib
import subprocess
import sys

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
W, H, FPS = 1920, 1080, 24
K = W / 1672                                             # storyboard pixels to film pixels
rng = np.random.default_rng(7)


def load(name):
    im = cv2.imread(str(HERE / 'storyboard' / f'{name}.png'))
    return cv2.resize(im, (W, round(im.shape[0] * K)), interpolation=cv2.INTER_CUBIC)[:H].astype(np.float32) / 255


def soft(m, s):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)


def poly(points, feather=1.5):
    m = np.zeros((H, W), np.float32)
    cv2.fillPoly(m, [np.round(np.array(points) * K).astype(np.int32)], 1.0, cv2.LINE_AA)
    return soft(m, feather)


def move(im, scale=1.0, about=(0, 0), by=(0, 0)):
    """Grown round a place, then shifted."""
    ax, ay = about[0] * K, about[1] * K
    m = np.float32([[scale, 0, ax * (1 - scale) + by[0] * K], [0, scale, ay * (1 - scale) + by[1] * K]])
    return cv2.warpAffine(im, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def cloud(cell, octaves=4):
    """Soft noise that fills the frame and some way past it."""
    out, size = np.zeros((H + 400, W + 800), np.float32), 1.0
    for _ in range(octaves):
        small = rng.random((max(2, int((H + 400) / cell)) + 2, max(2, int((W + 800) / cell)) + 2)).astype(np.float32)
        out += cv2.resize(small, (W + 800, H + 400), interpolation=cv2.INTER_CUBIC) * size
        cell, size = cell / 2, size / 2
    return (out - out.min()) / (out.max() - out.min())


def fill(im, hole, small=4):
    """What is behind a thing that was taken out: grown in from round it, with a little of the picture's grain."""
    s = (W // small, H // small)
    a = (cv2.resize(im, s, interpolation=cv2.INTER_AREA) * 255).astype(np.uint8)
    b = cv2.resize((hole > .02).astype(np.uint8), s, interpolation=cv2.INTER_NEAREST)
    g = cv2.resize(cv2.inpaint(a, cv2.dilate(b, np.ones((3, 3), np.uint8)), 6, cv2.INPAINT_TELEA).astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_CUBIC)
    g = soft(g, 5) + rng.normal(0, .006, (H, W, 1)).astype(np.float32)
    m = soft((hole > .02).astype(np.float32), 4)[..., None]
    return im * (1 - m) + g * m


def cut(im, box, sure, sure_not=()):
    """A thing cut out by colour from a box, with parts known to belong to it and parts known not to."""
    s = 2
    a = (cv2.resize(im, (W // s, H // s), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8)
    m = np.full(a.shape[:2], cv2.GC_BGD, np.uint8)
    q = lambda b: [int(v * K / s) for v in b]
    x0, y0, x1, y1 = q(box); m[y0:y1, x0:x1] = cv2.GC_PR_BGD
    for b in sure:
        x0, y0, x1, y1 = q(b); m[y0:y1, x0:x1] = cv2.GC_FGD
    for b in sure_not:
        x0, y0, x1, y1 = q(b); m[y0:y1, x0:x1] = cv2.GC_BGD
    cv2.grabCut(a, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 7, cv2.GC_INIT_WITH_MASK)
    out = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    n, ids, stats, _ = cv2.connectedComponentsWithStats(out)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 300:
            out[ids == i] = 0
    return np.clip(soft(cv2.resize(out.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR), 1.3), 0, 1)


def motes(t, n, colour, box, rise=(-6, -14), size=1.6, seed=3):
    """Specks of light drifting through a part of the frame."""
    r = np.random.default_rng(seed); layer = np.zeros((H, W), np.float32)
    x0, y0, x1, y1 = [v * K for v in box]
    for _ in range(n):
        px, py, ph, sp, a = r.random(5)
        x = x0 + ((px * (x1 - x0)) + rise[0] * t * (0.5 + sp) + np.sin(t * (0.6 + sp) + ph * 6.28) * 14) % (x1 - x0)
        y = y0 + ((py * (y1 - y0)) + rise[1] * t * (0.5 + sp)) % (y1 - y0)
        glow = (0.35 + 0.65 * a) * (0.6 + 0.4 * np.sin(t * (1.5 + 2 * sp) + ph * 9))
        cv2.circle(layer, (int(x * 8), int(y * 8)), int(size * (0.6 + a) * 8), float(glow), -1, cv2.LINE_AA, 3)
    return soft(layer, 1.3)[..., None] * np.array(colour[::-1], np.float32)


def save(name, seconds, frame):
    out = HERE / 'shots' / f'{name}.mp4'; out.parent.mkdir(exist_ok=True)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '15', '-preset', 'medium',
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-metadata', 'artist=Gokulan Krishnamoorthy', '-metadata', 'album=Beyound-U', str(out)], stdin=subprocess.PIPE)
    n = round(seconds * FPS)
    for i in range(n):
        p.stdin.write((np.clip(frame(i / FPS, i / (n - 1)) + rng.normal(0, .003, (H, W, 1)), 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait(); print(out.name, f'{seconds} s')


def looking_back():
    im = load('3-looking-back'); y, x = np.mgrid[0:H, 0:W].astype(np.float32) / K
    man = cut(im, (580, 250, 1245, 941), [(790, 300, 900, 420), (700, 500, 860, 780), (960, 540, 1030, 610), (1140, 440, 1200, 530), (720, 840, 960, 935), (1080, 640, 1160, 740), (930, 300, 985, 430)], [(1250, 0, 1672, 941), (600, 260, 740, 480)])
    man = np.maximum(man, poly([(905, 272), (950, 276), (985, 300), (1006, 345), (1013, 390), (1006, 440), (988, 462), (965, 470), (925, 440)], 1.2))      # the visor is as dark as the sky outside
    glass = soft((((x - 1090) / 492) ** 2 + ((y - 445) / 462) ** 2 < 1).astype(np.float32), 2)
    r = np.hypot(x - 1241, y - 381)
    halo = ease((260 - r) / 100) * glass
    behind = fill(im, np.maximum(halo, man * glass))
    for _ in range(46):                                                # stars where Earth and the astronaut were
        a, d = rng.random() * 6.28, rng.random() ** .5 * 330; cx, cy = 1180 + np.cos(a) * d, 430 + np.sin(a) * d
        cv2.circle(behind, (int(cx * K), int(cy * K)), 1, [float(v) for v in np.array([.8, .75, .7]) * (.3 + .6 * rng.random())], -1, cv2.LINE_AA)
    disc = ease((157 - r) / 3.0)[..., None]; light = np.maximum(0, im - behind) * (halo[..., None]) * (1 - man[..., None])
    earth = fill(im, man * (r < 240)) * disc; light = light * (1 - disc)
    room = 1 - glass; lamp = np.exp(-np.hypot(x - 300, y - 250) / 260)[..., None]; haze = cloud(420)

    def frame(t, k):
        e = ease(k * .9 + .05); s = 1.10 - .34 * e; at = (34 * e, -12 * e)
        out = move(behind, 1 + .012 * e, (1090, 440))
        d = move(disc[..., 0], s, (1241, 381), at)[..., None]
        out = out * (1 - d) + move(earth, s, (1241, 381), at) + move(light, s, (1241, 381), at) * (1.0 - .15 * e)
        mr, zr = move(room, 1 + .030 * e, (1090, 440))[..., None], move(im, 1 + .030 * e, (1090, 440))
        out = out * (1 - mr) + zr * mr
        mm, zm = move(man, 1 + .052 * e, (1000, 620), (0, 1.4 * np.sin(t * 1.5)))[..., None], move(im, 1 + .052 * e, (1000, 620), (0, 1.4 * np.sin(t * 1.5)))
        out = out * (1 - mm) + zm * mm
        out *= 1 + lamp * (.05 * np.sin(t * 2.1) + .03 * np.sin(t * 7.3 + 1))
        drift = haze[100:100 + H, int(60 + t * 12):int(60 + t * 12) + W]
        out += (np.array([.10, .055, .03], np.float32) * (glass * (1 - man) * np.clip(drift - .5, 0, 1))[..., None]) * .5
        return out + motes(t, 60, (1, .72, .38), (60, 170, 620, 700), (5, -9)) * .5
    save('3-looking-back', 6, frame)


def arrival():
    im = load('4-arrival'); y, x = np.mgrid[0:H, 0:W].astype(np.float32) / K
    ship = cut(im, (185, 525, 565, 745), [(240, 615, 330, 700), (345, 590, 440, 640), (470, 575, 540, 600), (210, 650, 290, 725)])
    zone = poly([(0, 690), (190, 600), (330, 520), (470, 530), (580, 565), (570, 610), (470, 690), (320, 755), (120, 830), (0, 850)], 14)
    behind = fill(im, np.maximum(zone, soft(ship, 6)))
    for _ in range(40):
        cx, cy = rng.uniform(0, 570), rng.uniform(530, 830)
        if zone[min(H - 1, int(cy * K)), int(cx * K)] > .5:
            cv2.circle(behind, (int(cx * K), int(cy * K)), 1, [float(v) for v in np.array([.95, .8, .85]) * (.25 + .6 * rng.random())], -1, cv2.LINE_AA)
    solid = ship[..., None]; light = np.maximum(0, im - behind) * (zone * (1 - ship))[..., None]
    pts = np.array([(817, 941), (900, 735), (1010, 595), (1180, 468), (1340, 410), (1500, 384)], np.float64)      # the near world's edge, as a circle
    a = np.c_[2 * pts, np.ones(len(pts))]; c = np.linalg.lstsq(a, (pts ** 2).sum(1), rcond=None)[0]; rad = np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
    world = ease((rad + 14 - np.hypot(x - c[0], y - c[1])) / 16)
    star = np.clip(im.min(2) - soft(im.min(2), 4), 0, 1) * (world < .01) * 3.0
    sun = np.hypot(x - 847, y - 338); ray = np.arctan2(y - 338, x - 847); blink = rng.random((H // 24 + 2, W // 24 + 2)).astype(np.float32)
    phase = cv2.resize(blink, (W, H), interpolation=cv2.INTER_NEAREST) * 6.28

    def frame(t, k):
        e = k * .85 + ease(k) * .15
        out = move(behind, 1 + .035 * e, (847, 338))
        out += (star * (.45 * np.sin(t * 2.2 + phase)))[..., None] * .5
        beam = .5 + .5 * np.sin(ray * 8 + t * .35) * np.sin(ray * 5 - t * .22)
        out += (np.exp(-sun / 46) * (.10 + .06 * np.sin(t * 1.3)) + np.exp(-sun / 190) * beam * .10)[..., None] * np.array([.35, .68, 1.0], np.float32)
        mw = move(world, 1 + .085 * e, (1672, 1000), (-8 * e, 0))[..., None]
        out = out * (1 - mw) + move(im, 1 + .085 * e, (1672, 1000), (-8 * e, 0)) * mw
        s, by = .90 + .24 * e, (-95 + 215 * e, 46 - 104 * e)
        f = 1 + .10 * np.sin(t * 23) + .07 * np.sin(t * 37 + 1)
        ms = move(solid[..., 0], s, (380, 640), by)[..., None]
        return out * (1 - ms) + move(im, s, (380, 640), by) * ms + move(light, s, (380, 640), by) * f
    save('4-arrival', 7, frame)


def altars():
    im = load('5-the-altars-wake'); y, x = np.mgrid[0:H, 0:W].astype(np.float32) / K
    edge = [lambda v: 494 - v * .1647, lambda v: 893 - v * .1541, lambda v: 1314 - v * .1562]
    part = (x > edge[0](y)).astype(int) + (x > edge[1](y)) + (x > edge[2](y))
    beams, wake = [207, 628, 1049, 1467], [.45, 1.15, 1.85, 2.55]
    dark = im.copy()
    for bx in beams:                                                   # the sky without its beam: across from one side to the other
        l, r = int((bx - 30) * K), int((bx + 30) * K); top = int(424 * K)
        a, b = soft(im[:top, l - 6:l].mean(1, keepdims=True).astype(np.float32), 2), soft(im[:top, r:r + 6].mean(1, keepdims=True).astype(np.float32), 2)
        a, b = a.reshape(top, 1, 3), b.reshape(top, 1, 3); u = np.linspace(0, 1, r - l, dtype=np.float32)[None, :, None]
        g = a * (1 - u) + b * u; w = np.clip(np.minimum(u, 1 - u) * 8, 0, 1); w = w * np.clip((top - np.arange(top)) / (14 * K), 0, 1)[:, None, None]
        dark[:top, l:r] = im[:top, l:r] * (1 - w) + g * w
    light = np.maximum(0, im - dark)
    tint = np.array([[.10, .32, 1.0], [1.0, .62, .22], [.30, 1.0, .38], [.15, .72, 1.0]], np.float32)
    asleep = dark * np.array([.46, .36, .30], np.float32) + dark.mean(2, keepdims=True) * np.array([.10, .07, .05], np.float32)
    cx = np.choose(part, beams).astype(np.float32); dx, dy = (x - cx), (y - 560) * 2.9; rr = np.hypot(dx, dy) + 1e-3
    ring = ease((rr - 120) / 60) * ease((330 - rr) / 90) * (y > 520); tx, ty = -dy / rr, dx / rr / 2.9
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); grain = cloud(260)
    shard = np.hypot(x - cx, (y - 455) * .8)

    def swirl(src, t):
        a = (t / 3 + grain[100:100 + H, 100:100 + W] * .8) % 1; b = (a + .5) % 1; out = []
        for p in (a, b):
            q = (p - .5) * 60 * K * ring; out.append(cv2.remap(src, gx - (tx * q).astype(np.float32), gy - (ty * q).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101))
        w = np.abs(2 * a - 1)[..., None]; return out[0] * (1 - w) + out[1] * w

    def frame(t, k):
        lit = swirl(dark, t); on, flash, reach = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
        for i, w in enumerate(wake):
            m = part == i; s = t - w
            on[m] = ease(s / .35); flash[m] = np.exp(-max(s, 0) * 3.2) if s > 0 else 0
            reach = np.where(m, np.clip((y - (455 - max(s, 0) * 1900)) / 40, 0, 1), reach)
            stir = ease((s + .45) / .45) * (s < 0)                     # a glow in the shard just before
            on[m] = np.maximum(on[m], .30 * stir * np.exp(-shard[m] / 60))
        o, f = on[..., None], flash[..., None]; hue = tint[part]
        out = asleep * (1 - o) + lit * o
        out += light * (reach * on)[..., None] * (1 + .10 * np.sin(t * 19) + f * .9)
        out += hue * f * (np.exp(-shard / 130)[..., None] * 1.0 + .16) + hue * (o * np.exp(-shard / 70)[..., None]) * (.10 + .05 * np.sin(t * 3 + part[..., None]))
        seam = np.ones((H, W), np.float32)
        for g in edge: seam *= np.clip((np.abs(x - g(y)) - 2.2) / 1.6, 0, 1)
        return move(out * seam[..., None], 1.01 + .05 * ease(k), (836, 470)) + motes(t, 70, (1, .86, .6), (0, 120, 1672, 900), (3, -22), 1.3) * .35 * ease((t - .5) / 2)
    save('5-the-altars-wake', 5, frame)


if __name__ == '__main__':
    for n in sys.argv[1:] or ['3', '4', '5']:
        {'3': looking_back, '4': arrival, '5': altars}[n]()
