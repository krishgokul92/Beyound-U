# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Sound effects for the game: the takes are cut out of each recording, evened out and set to one peak level.

Run from the repository root: python art/sfx/effects.py
Needs ffmpeg and numpy. Reads art/sfx/<key>.flac (the sound as it was made), writes
game/public/audio/sfx/<key>_<take>.m4a, and lists the takes in game/public/audio/manifest.json.
The game picks one of the takes at random each time. The keys are the ones game/src/ui/sound.js asks for.
"""
import json
import pathlib
import subprocess

import numpy as np

# key: title, the takes (start and end in seconds), and how strongly quiet parts are raised (1 = not at all).
EFFECTS = {
    'harvest_plant': ('Harvest - Plant', [(0.14, 0.68), (1.945, 2.42)], 2.6),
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


def no_rumble(x):
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return np.fft.irfft(np.fft.rfft(x, axis=0) / (1 + (RUMBLE / np.maximum(f, 1)) ** 4)[:, None], len(x), axis=0)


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


def take(x, start, end, ratio):
    s = x[int(start * RATE):int(end * RATE)]
    s = even_out(no_rumble(s - s.mean(0)), ratio)
    a, b = int(0.002 * RATE), int(0.06 * RATE)            # no click at either end
    s[:a] *= np.linspace(0, 1, a)[:, None]
    s[-b:] *= np.linspace(1, 0, b)[:, None] ** 2
    return s * (10 ** (PEAK / 20) / np.abs(s).max())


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
    for key, (title, takes, ratio) in EFFECTS.items():
        x = read(SRC / f'{key}.flac')
        sfx[key] = []
        for n, (start, end) in enumerate(takes, 1):
            write(take(x, start, end, ratio), OUT / 'sfx' / f'{key}_{n}.m4a', title)
            sfx[key].append(f'./audio/sfx/{key}_{n}.m4a')
        print(f'{key}: {len(takes)} takes')
    manifest['sfx'] = dict(sorted(sfx.items()))
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
