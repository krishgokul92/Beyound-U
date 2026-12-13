# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Music for the game: each track's ending is blended into its opening, so the game can repeat it with no gap.

Run from the repository root: python art/music/loop.py
Needs ffmpeg and numpy. Reads art/music/<key>.flac (the track as it was made), writes
game/public/audio/music/<key>.m4a, and lists it in game/public/audio/manifest.json.
A key is title (the title screen, and the opening film by way of art/film/film.py) or <world>_<day|night|danger>, the names the
game looks for (see game/src/ui/music.js).
"""
import json
import pathlib
import re
import subprocess

import numpy as np

# key: title, where the loop ends (seconds), and how long the ending blends into the opening (seconds).
# The end comes before any fade-out, at a point whose chords match the opening's. A blend of 0 is for a track that comes to rest
# by itself: it starts again on the beat after its last chord, with that chord still ringing.
TRACKS = {
    'title': ('Beyound-U - Title Theme', 116.65, 0),
    'ember_day': ('Ember - Day', 113.0, 8.0),
    'ember_night': ('Ember - Night', 104.0, 8.0),
}
# A track played in another order than it was made: its pieces (from, to: seconds). Each ends on the beat the next begins on, and the
# last one ends where the first begins. Danger begins on its strongest stretch, because most chases are short; its first 4.8 s (one
# blow, then near silence) are left out.
PIECES = {'ember_danger': ('Ember - Danger', [(33.63, 55.35), (4.836, 33.63)])}
# For now every world plays Ember's music (decided 2026-12-13). A world's own track, once made, is used instead.
SHARED = {'frost': 'ember', 'verdant': 'ember', 'ash': 'ember', 'earth': 'ember'}
MOODS = ('day', 'night', 'danger')
RATE = 44100
LOUDNESS = -16.0          # every track is set to the same loudness (LUFS), so worlds sound alike in level
ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / 'art' / 'music'
OUT = ROOT / 'game' / 'public' / 'audio'
COPYRIGHT = '(c) 2026 Gokulan Krishnamoorthy - Beyound-U - CC BY-NC 4.0 (LICENSE-ASSETS.md) - keep the credit (see NOTICE)'


def read(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(RATE), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def loop(x, end, blend):
    """The opening's first `blend` seconds fade in under the ending, which fades out: the last sample leads straight into the first."""
    e, b = int(end * RATE), int(blend * RATE)
    out = x[:e - b].copy()
    if not b:
        ring = x[e:]
        out[:len(ring)] += ring * np.linspace(1, 0, len(ring))[:, None]
        return out
    t = np.linspace(0, np.pi / 2, b, endpoint=False)[:, None]
    out[:b] = x[e - b:e] * np.cos(t) + x[:b] * np.sin(t)
    return out


def pieces(x, parts, blend=0.02):
    """The pieces one after the other, each running into the next over its last `blend` seconds. The end leads into the first as it was played."""
    out, b = np.zeros((0, 2), np.float32), int(blend * RATE)
    for start, end in parts:
        piece = x[int(start * RATE) - (b if len(out) else 0):int(end * RATE)].copy()
        if len(out):
            t = np.linspace(0, np.pi / 2, b)[:, None]
            piece[:b] = out[-b:] * np.cos(t) + piece[:b] * np.sin(t)
            out = out[:-b]
        out = np.concatenate([out, piece])
    return out


def loudness(x):
    log = subprocess.run(['ffmpeg', '-v', 'info', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'],
                         input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stderr.decode()
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', log)[-1])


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
    music = {}                                                  # rebuilt each run; the effects and ambience lists are kept
    made = {**{key: (title, lambda x, end=end, blend=blend: loop(x, end, blend)) for key, (title, end, blend) in TRACKS.items()},
            **{key: (title, lambda x, parts=parts: pieces(x, parts)) for key, (title, parts) in PIECES.items()}}
    for key, (title, build) in made.items():
        x = build(read(SRC / f'{key}.flac'))
        gain = 10 ** ((LOUDNESS - loudness(x)) / 20)
        x = x * min(gain, 0.98 / np.abs(x).max())             # never clip
        write(x, OUT / 'music' / f'{key}.m4a', title)
        music[key] = f'./audio/music/{key}.m4a'
        print(f'{key}: {len(x) / RATE:.1f} s loop, {loudness(x):.1f} LUFS')
    for world, source in SHARED.items():
        for mood in MOODS:
            key, src = f'{world}_{mood}', f'{source}_{mood}'
            if key in made:
                continue
            if src in music:
                music[key] = music[src]
    manifest['music'] = dict(sorted(music.items()))
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
