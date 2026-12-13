# Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
"""Build the game and pack the Windows version: release/beyound-u-windows.zip, a folder with Beyound-U.exe in it.

    cd desktop && npm install           (once: Electron, the window the game runs in)
    python game/tools/pack_windows.py

The window itself is desktop/main.js. The same zip goes to itch.io and to the GitHub release. Run it on Windows: putting
the icon and the name on the exe needs it.
"""
import json, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESK, WORK, OUT = ROOT / 'desktop', ROOT / 'desktop' / 'build', ROOT / 'release' / 'beyound-u-windows.zip'
PAPERS = ['LICENSE', 'LICENSE-ASSETS.md', 'NOTICE', 'CREDITS.md', 'THIRD_PARTY_NOTICES.md']     # the licences go with every copy
NAME, AUTHOR, MB = 'Beyound-U', 'Gokulan Krishnamoorthy', 1024 * 1024
README = f"""BEYOUND-U
A game by {AUTHOR}

To play: keep this folder together and open Beyound-U.exe. It needs Windows 10 or 11, 64-bit, and no internet.

The first time, Windows may say "Windows protected your PC", because the game has no paid certificate.
Choose More info, then Run anyway.

F11 or Alt+Enter changes between full screen and a window. If the game runs slowly, choose Light graphics in Settings.
Your game saves itself on this computer. To move a game from the browser version, use Save a copy there and Load a copy here.

The newest version: https://krishgokul.itch.io/beyound-u
The source: https://github.com/krishgokul92/Beyound-U
"""

def run(*cmd, cwd=ROOT):
    done = subprocess.run([shutil.which(cmd[0]), *map(str, cmd[1:])], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if done.returncode: sys.exit(f'{" ".join(map(str, cmd))} failed:\n{done.stdout}\n{done.stderr}')

if not (DESK / 'node_modules').exists(): sys.exit('First: cd desktop && npm install')
pkg = json.loads((DESK / 'package.json').read_text(encoding='utf-8'))
run('npm', 'run', 'build', cwd=ROOT / 'game')

# what goes into the exe's folder: the window, and the game as it is on itch.io
if WORK.exists(): shutil.rmtree(WORK)
app = WORK / 'app'
app.mkdir(parents=True)
for name in ('main.js', 'preload.js'): shutil.copy(DESK / name, app)
(app / 'package.json').write_text(json.dumps({k: pkg[k] for k in ('name', 'productName', 'version', 'description', 'author', 'license', 'main')}), encoding='utf-8')
shutil.copytree(ROOT / 'game' / 'dist', app / 'game')

run('npx', '--no-install', 'electron-packager', app, NAME, '--platform=win32', '--arch=x64', f'--electron-version={json.loads((DESK / "node_modules/electron/package.json").read_text())["version"]}',
    f'--out={WORK}', '--asar', '--no-prune', '--overwrite', f'--icon={DESK / "icon.ico"}', f'--app-copyright=© 2026 {AUTHOR}', f'--win32metadata.CompanyName={AUTHOR}', f'--win32metadata.FileDescription={NAME}', cwd=DESK)
made = WORK / f'{NAME}-win32-x64'
exe = made / f'{NAME}.exe'
# the exe runs this game and nothing else: it cannot be started as a plain Node.js, with other code or with a debugger
run('npx', '--no-install', 'electron-fuses', 'write', '--app', exe, 'RunAsNode=off', 'EnableNodeOptionsEnvironmentVariable=off', 'EnableNodeCliInspectArguments=off', 'OnlyLoadAppFromAsar=on', cwd=DESK)
for p in (made / 'locales').iterdir():          # the window has no words of its own but the save and open boxes, and Windows has those
    if p.name != 'en-US.pak': p.unlink()
papers = made / 'licences'
papers.mkdir()
for name in PAPERS: shutil.copy(ROOT / name, papers)
(made / 'LICENSE').rename(papers / 'ELECTRON-LICENSE.txt')
(made / 'LICENSES.chromium.html').rename(papers / 'CHROMIUM-LICENSES.html')
(made / 'version').unlink(missing_ok=True)
(made / 'README.txt').write_text(README, encoding='utf-8', newline='\r\n')

OUT.parent.mkdir(exist_ok=True)
files = {f'{NAME}/{p.relative_to(made).as_posix()}': p for p in sorted(made.rglob('*')) if p.is_file()}
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name, p in files.items(): z.write(p, name)
with zipfile.ZipFile(OUT) as z: assert z.testzip() is None and set(z.namelist()) == set(files)
print(f'{OUT.relative_to(ROOT).as_posix()}: version {pkg["version"]}, {len(files)} files, {sum(p.stat().st_size for p in files.values()) / MB:.0f} MB, {OUT.stat().st_size / MB:.0f} MB to upload')
