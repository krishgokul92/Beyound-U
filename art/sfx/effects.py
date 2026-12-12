# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Sound effects for the game: the takes are cut out of each recording, evened out and levelled against each other.

Run from the repository root: python art/sfx/effects.py
Needs ffmpeg and numpy. Reads art/sfx/<key>.flac (the sound as it was made), writes
game/public/audio/sfx/<key>_<take>.m4a, and lists the takes in game/public/audio/manifest.json.
The game picks one of the takes at random each time. The keys are the ones game/src/ui/sound.js asks for.
"""
import json
import pathlib
import subprocess

import numpy as np

# key: title, the takes (start and end in seconds), how strongly quiet parts are raised (1 = not at all), and then
#   loud   how loud the loudest tenth of a second is, in dBFS (left out: the peak is set to PEAK instead)
#   floor  Hz, sound below this is removed (left out: RUMBLE); lower for the big, deep sounds
#   top    Hz, sound above this is removed (left out: nothing is)
EFFECTS = {
    'harvest_plant': ('Harvest - Plant', [(0.14, 0.68), (1.945, 2.42)], 2.6, {}),
    'harvest_rock': ('Harvest - Rock', [(0.0, 0.8), (1.48, 1.92)], 2.0, {'loud': -22}),
    'harvest_metal': ('Harvest - Metal', [(0.09, 0.68), (1.28, 1.75), (2.18, 2.85)], 1.8, {'loud': -24}),
    'use': ('Use an item', [(0.09, 1.1), (1.56, 2.9)], 1.5, {'loud': -24}),
    'hurt': ('Hurt', [(0.26, 0.9), (2.01, 2.65)], 1.4, {'loud': -17}),
    # footsteps, one world's ground each
    'step_ember': ('Footsteps - Ember', [(0.0, 0.3), (0.80, 1.12), (1.66, 1.92), (2.29, 2.55)], 1.4, {'loud': -24}),
    'step_frost': ('Footsteps - Frost', [(0.0, 0.5), (1.0, 1.5), (2.02, 2.52)], 1.4, {'loud': -25}),
    'step_verdant': ('Footsteps - Verdant', [(0.0, 0.38), (1.17, 1.55), (2.26, 2.6)], 1.4, {'loud': -25}),
    'step_ash': ('Footsteps - Ash', [(0.0, 0.42), (1.0, 1.42), (2.02, 2.46)], 1.4, {'loud': -25}),
    'step_earth': ('Footsteps - Earth', [(0.01, 0.3), (1.17, 1.46)], 1.4, {'loud': -24}),
    # fighting and creatures
    'shot': ('Blaster', [(0.2, 0.85), (2.07, 2.7)], 1.3, {'loud': -19}),
    'hit': ('Hit', [(0.17, 0.75), (1.95, 2.55)], 1.3, {'loud': -18}),
    'swing': ('Pickaxe swing', [(0.04, 0.45), (1.02, 1.45), (2.07, 2.55)], 1.0, {'loud': -23}),
    'flare': ('Flare', [(0.0, 2.6)], 4.0, {'loud': -20}),
    'spotted': ('Hunter - Growl', [(0.08, 2.62)], 1.0, {'loud': -18}),
    'lunge': ('Hunter - Bite', [(0.05, 0.98), (2.0, 2.78)], 1.0, {'loud': -18}),
    'kill': ('Hunter - Beaten', [(0.22, 2.3)], 1.0, {'loud': -19}),
    'spit': ('Spitter', [(0.14, 1.02), (1.81, 2.8)], 1.0, {'loud': -19}),
    'splash': ('Fire lands', [(0.09, 0.82), (1.88, 2.85)], 1.0, {'loud': -19}),
    'emerge': ('Out of the ground', [(0.01, 2.7)], 1.3, {'loud': -16, 'floor': 40}),
    'dig': ('Digging in', [(0.1, 2.4)], 1.3, {'loud': -23}),
    'scrapjaw': ('Scrapjaw unfolds', [(0.06, 2.5)], 1.2, {'loud': -18}),
    # machines, the big moments and the flights
    'built': ('Building placed', [(0.02, 1.08)], 1.4, {'loud': -18, 'floor': 40}),
    'drive': ('Rover starts', [(0.06, 2.4)], 1.0, {'loud': -24}),
    'howl': ('First night', [(0.0, 3.95)], 1.0, {'loud': -22}),
    'roar': ('Warden roar', [(0.04, 3.9)], 1.0, {'loud': -14, 'floor': 35}),
    'boom': ('Explosion', [(0.0, 3.3)], 1.0, {'loud': -14, 'floor': 30}),
    'rocket': ('Rocket', [(0.1, 4.95)], 1.0, {'loud': -17, 'floor': 30, 'top': 1100}),   # the recording hisses and whistles at 4.3 kHz
    'jump': ('Space jump', [(0.0, 4.9)], 1.0, {'loud': -17, 'floor': 35}),
}
RATE = 44100
PEAK = -4.0               # dBFS, the loudest point of every take
QUIET = -38.0             # dBFS, levels above this are evened out
RUMBLE = 60.0             # Hz, sound below this is removed
ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / 'art' / 'sfx'
OUT = ROOT / 'game' / 'public' / 'audio'
COPYRIGHT = '(c) 2026 Gokulan Krishnamoorthy - Beyound-U - CC BY-NC 4.0 (LICENSE-ASSETS.md) - keep the credit (see NOTICE)'


def read(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(RATE), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def between(x, floor, top):
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    keep = 1 / (1 + (floor / np.maximum(f, 1)) ** 4)
    if top:
        keep = keep / (1 + (f / top) ** 4)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * keep[:, None], len(x), axis=0)


def even_out(x, ratio):
    """Bring a sharp start and a quiet tail closer together: the level is followed 2 ms ahead and falls over 30 ms."""
    level, ahead = np.abs(x).max(1), int(0.002 * RATE)
    padded = np.concatenate([level, np.zeros(ahead)])
    peaks = np.max(np.stack([padded[i:i + len(level)] for i in range(0, ahead, 8)]), 0)
    follow, now, fall = np.zeros(len(level)), 0.0, np.exp(-1 / (0.030 * RATE))
    for i, v in enumerate(peaks):
        now = max(v, now * fall)
        follow[i] = now
    over = np.maximum(0, 20 * np.log10(follow + 1e-9) - QUIET)
    smooth = np.hanning(ahead)
    return x * np.convolve(10 ** (-over * (1 - 1 / ratio) / 20), smooth / smooth.sum(), 'same')[:, None]


def loudest(x):
    """The level of the loudest tenth of a second, in dBFS."""
    w = min(int(0.1 * RATE), len(x))
    total = np.cumsum(np.concatenate([[0], (x ** 2).mean(1)]))
    return 10 * np.log10((total[w:] - total[:-w]).max() / w + 1e-12)


def take(x, start, end, ratio, loud=None, floor=RUMBLE, top=None):
    s = x[int(start * RATE):int(end * RATE)]
    s = even_out(between(s - s.mean(0), floor, top), ratio)
    a, b = int(0.002 * RATE), int((0.06 if len(s) < RATE else 0.3) * RATE)      # no click at either end; long ones fade out
    s[:a] *= np.linspace(0, 1, a)[:, None]
    s[-b:] *= np.linspace(1, 0, b)[:, None] ** 2
    peak = 10 ** (PEAK / 20) / np.abs(s).max()
    return s * (peak if loud is None else min(10 ** ((loud - loudest(s)) / 20), 0.89 / np.abs(s).max()))


def write(x, path, title):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-',
                    '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart',
                    '-metadata', f'title={title}', '-metadata', 'artist=Gokulan Krishnamoorthy',
                    '-metadata', 'album=Beyound-U', '-metadata', f'copyright={COPYRIGHT}', str(path)],
                   input=x.astype(np.float32).tobytes(), check=True)


def main():
    manifest_path = OUT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    sfx = {}                                                    # rebuilt each run; the music and ambience lists are kept
    for key, (title, takes, ratio, more) in EFFECTS.items():
        x = read(SRC / f'{key}.flac')
        sfx[key], levels = [], []
        for n, (start, end) in enumerate(takes, 1):
            s = take(x, start, end, ratio, **more)
            write(s, OUT / 'sfx' / f'{key}_{n}.m4a', title)
            levels.append(f'{loudest(s):.0f} dB, peak {20 * np.log10(np.abs(s).max()):.0f}')
            sfx[key].append(f'./audio/sfx/{key}_{n}.m4a')
        print(f'{key}: {len(takes)} take{"s" if len(takes) > 1 else ""} ({"; ".join(levels)})')
    manifest['sfx'] = dict(sorted(sfx.items()))
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
