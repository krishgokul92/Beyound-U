# Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
"""Build the game and pack it for itch.io: release/beyound-u-web.zip, uploaded there as "This file will be played in the browser".

    python game/tools/pack_itch.py

It stops if the build breaks one of itch.io's rules for browser games (https://itch.io/docs/creators/html5): at most 1,000
files, 500 MB in all, 200 MB a file, 240 characters a path, index.html at the top, and no address that starts at the
root of the site, as the game is served from a folder.
"""
import re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST, OUT = ROOT / 'game' / 'dist', ROOT / 'release' / 'beyound-u-web.zip'
PAPERS = ['LICENSE', 'LICENSE-ASSETS.md', 'NOTICE', 'CREDITS.md', 'THIRD_PARTY_NOTICES.md']     # the licences go with every copy
MB = 1024 * 1024

subprocess.run([shutil.which('npm'), 'run', 'build'], cwd=ROOT / 'game', check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
files = {p.relative_to(DIST).as_posix(): p for p in sorted(DIST.rglob('*')) if p.is_file()}
files |= {f'licences/{name}': ROOT / name for name in PAPERS}

wrong = []
sizes = {name: p.stat().st_size for name, p in files.items()}
if 'index.html' not in files: wrong.append('no index.html at the top')
if len(files) > 1000: wrong.append(f'{len(files)} files (1,000 at most)')
if sum(sizes.values()) > 500 * MB: wrong.append(f'{sum(sizes.values()) / MB:.0f} MB in all (500 at most)')
wrong += [f'{n}: {s / MB:.0f} MB (200 at most)' for n, s in sizes.items() if s > 200 * MB]
wrong += [f'{n}: path too long' for n in files if len(n) > 240]
for name, p in files.items():
    if name.endswith(('.html', '.css', '.js', '.json')):
        for a in re.findall(r'''(?:(?:src|href)=|url\(|fetch\()["'`]?(/[\w][^"'`)\s>]*)|"(/(?:audio|models|icons|film|title)/[^"]*)"''', p.read_text(encoding='utf-8')): wrong.append(f'{name}: {a[0] or a[1]} starts at the root of the site')
if wrong: sys.exit('Not packed:\n  ' + '\n  '.join(wrong))

OUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name, p in files.items(): z.write(p, name)
with zipfile.ZipFile(OUT) as z: assert z.testzip() is None and set(z.namelist()) == set(files)
print(f'{OUT.relative_to(ROOT).as_posix()}: {len(files)} files, {sum(sizes.values()) / MB:.0f} MB, {OUT.stat().st_size / MB:.0f} MB to upload')
