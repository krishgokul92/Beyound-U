# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Build, check, export and render the plants, materials and scenery of the ice planet `frost`.
blender -b --factory-startup -P export_frost.py -- <out_dir> [render_dir | norender] [only=name,name]

One GLB per variant, vertex colours, +Z up, origin at ground centre, base sunk 3-5 cm.
Every model is checked for floating parts with integrity.py before export. Harvestable
variant 0 is also rendered as a 256x256 transparent icon into game/public/icons."""
import math, os, shutil, sys
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
from kit import T, Rx, Ry, Rz

_argv = sys.argv
sys.argv = ['integrity', '--']
import integrity
sys.argv = _argv

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ONLY = next((a[5:].split(',') for a in ARGS[1:] if a.startswith('only=')), None)
rest = [a for a in ARGS[1:] if not a.startswith('only=')]
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'frost'))
GAME_MODELS = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public', 'models'))
GAME_ICONS = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public', 'icons'))
os.makedirs(OUT, exist_ok=True)

FLOOR, FLOOR_LT = '#8FBDF0', '#C2E0FF'
ICE, ICE_LT, ICE_DK, ICE_CORE = '#A8D4FA', '#E4F2FF', '#5F94DC', '#3565BC'
SNOW, SNOW_DK = '#EEF5FC', '#B4CEEC'
MINT, MINT_LT, MINT_DK = '#9FE6C0', '#CFF5DC', '#5FB592'
STONE, STONE_LT = '#34344E', '#4E5274'
BUSH, BUSH_LT, BUSH_DK = '#22347A', '#3554A6', '#161E4C'
PINK, PINK_DK, BERRY_CREAM = '#FF7396', '#D9456E', '#FFE7C2'
RUST, RUST_LT, IRON = '#8E3E26', '#C0642E', '#3E2430'
CRYO_A, CRYO_B, CRYO_C = '#E8F8FF', '#8FE4F6', '#C2F0FC'


def mix(a, b, t):
    return kit.col(a).lerp(kit.col(b), t)


def along(pos, direction, spin=0.0):
    """Matrix that puts local +Z along a direction at a position."""
    return T(Vector(pos)) @ Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Rz(spin)


def polar(az, el, r=1.0):
    return Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * r


def beam(b, p0, p1, w, color, ext=0.03, **kw):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, **kw)


def shard(b, base, d, r, h, cols, sides=4, bands=2, sink=0.05, jag=0.0, squash=1.0, spin=0.0, mat='gloss', dark=None):
    """A pointed spike along d. cols: one colour per band; the tip takes the last one.
    dark: a colour every other side leans towards (the darker core showing through)."""
    rng = b.rng
    j = lambda s=1.0: rng.uniform(-jag, jag) * r * s
    if bands == 3:
        rings = [(0, 0, -sink, r, r * squash), (j(), j(), h * 0.36, r * 0.84, r * 0.84 * squash),
                 (j(), j(), h * 0.70, r * 0.52, r * 0.52 * squash), (j(.5), j(.5), h, 0, 0)]
    elif bands == 2:
        rings = [(0, 0, -sink, r, r * squash), (j(), j(), h * 0.52, r * 0.72, r * 0.72 * squash), (j(.5), j(.5), h, 0, 0)]
    else:
        rings = [(0, 0, -sink, r, r * squash), (0, 0, h, 0, 0)]

    def band(i, k):
        c = kit.col(cols[min(i, len(cols) - 1)])
        return c.lerp(kit.col(dark), 0.55) if dark and k % 2 else c
    return b.loft(rings, cols[-1], sides=sides, caps=(False, False), band=band, mat=mat, m=along(base, d, spin))


# ---------------------------------------------------------------- harvestables

def lichen(b, v):
    """Flat overlapping rosette plates on a small dark stone, rims glowing."""
    sx, sy, sz = ((0.21, 0.18, 0.14), (0.27, 0.15, 0.12))[v]
    b.rock((0, 0, 0), (sx, sy, sz), npts=(11, 9)[v], flat=0.3, side=STONE, top=STONE_LT, under='plum')

    def plate(pos, yaw, tilt, R, sides):
        m = T(pos) @ Rz(yaw) @ Ry(tilt)
        b.loft([(0, 0, -0.10, R * 0.22, R * 0.22), (0, 0, 0, R * 0.97, R * 0.97), (0, 0, -0.03, 0, 0)], MINT, sides=sides,
               caps=(False, False), band=lambda i, k: MINT_DK if i == 0 else (MINT, MINT_LT)[k % 2], m=m, phase=yaw * 0.7)
        b.loft([(0, 0, -0.008, R, R), (0, 0, 0.016, R * 0.80, R * 0.80)], MINT_LT, sides=sides, caps=(False, False),
               mat='glow_leaf', m=m, phase=yaw * 0.7)
    if v == 0:
        plate((0.03, 0.02, 0.125), 0.3, 0.10, 0.17, 6)
        plate((-0.15, -0.09, 0.075), 3.7, 0.42, 0.155, 6)
        plate((0.15, -0.12, 0.07), 5.6, 0.45, 0.14, 5)
        plate((0.02, 0.19, 0.07), 1.5, 0.45, 0.13, 5)
        plate((-0.17, 0.10, 0.05), 2.6, 0.50, 0.10, 5)
    else:
        plate((-0.14, 0.0, 0.105), 3.0, 0.15, 0.15, 5)
        plate((0.15, 0.02, 0.10), 0.2, 0.18, 0.13, 5)
        plate((-0.20, -0.13, 0.05), 3.9, 0.50, 0.12, 5)
        plate((0.02, -0.15, 0.06), 4.7, 0.48, 0.125, 5)
        plate((0.22, 0.13, 0.05), 0.8, 0.50, 0.11, 5)
        plate((-0.04, 0.15, 0.06), 1.7, 0.50, 0.10, 4)


def snowberry(b, v):
    """Low spiky dark-blue bush with fat pink berries capped in cream."""
    c = Vector((0, 0, (0.09, 0.115)[v]))
    b.ball(c, (0.15, 0.13)[v], BUSH_DK, sides=5, rings=3, squash=((1, 1, 0.85), (1, 1, 1.18))[v])

    def spike(az, el, length, r=0.055):
        d = polar(az, el)
        shard(b, c + d * 0.05, d, r, length, [(BUSH, BUSH_LT)[int(az * 3) % 2]], sides=4, bands=1, sink=0.0, mat='matte', spin=az)

    def berry(az, el, dist, r, sides=5):
        p = c + polar(az, el, dist)
        b.loft(
            [(0, 0, -r * 0.95, 0, 0), (0, 0, -r * 0.45, r * 0.9, r * 0.9), (0, 0, r * 0.45, r * 0.9, r * 0.9), (0, 0, r * 0.95, 0, 0)],
            lambda f, z0=p.z: BERRY_CREAM if f.calc_center_median().z > z0 + r * 0.45 else PINK_DK,
            sides=sides, caps=(False, False), band=lambda i, k: (PINK, '#FF8FA8')[k % 2] if i == 1 else None, mat='gloss',
            m=along(p, polar(az, el) + Vector((0, 0, 0.8)), az))
    if v == 0:
        for i in range(9):
            spike(0.2 + i * 0.698, (0.02, 0.42)[i % 2], (0.27, 0.24)[i % 2])
        for i in range(4):
            spike(1.2 + i * 1.571, 0.80, 0.26, 0.05)
        spike(0.0, 1.5, 0.26, 0.05)
        for i in range(4):
            berry(0.42 + i * 1.571, 0.95, 0.19, (0.090, 0.080, 0.086, 0.078)[i])
    else:
        for i in range(8):
            spike(0.5 + i * 0.785, 0.05 + 0.1 * (i % 2), 0.24, 0.05)
        for i in range(5):
            spike(0.3 + i * 1.257, 0.95, 0.36, 0.06)
        for i in range(3):
            spike(1.0 + i * 2.094, 1.35, 0.42, 0.06)
        for i in range(3):
            berry(0.9 + i * 2.094, 0.42, 0.20, (0.105, 0.095, 0.10)[i], sides=6)


def icemelt(b, v):
    """Clear angular ice blocks and icicles round a glowing core."""
    b.loft([(0, 0, -0.04, 0.31, 0.27), (0, 0, 0.045, 0.24, 0.21)], SNOW, sides=6, band=lambda i, k: SNOW_DK)
    blockcol = lambda f: ICE_LT if f.normal.z > 0.5 else (ICE if f.normal.z > -0.3 else ICE_DK)

    def block(az, dist, size, tilt, yaw, slant=(0.03, 0.0), z=None):
        x, y = math.cos(az) * dist, math.sin(az) * dist
        b.box((x, y, size[2] / 2 - 0.02 if z is None else z), size, blockcol, rot=Rz(az + yaw) @ Ry(tilt), taper=(0.78, 0.86),
              slant=slant, mat='gloss')

    def icicle(az, dist, h, lean, r=0.055):
        p = Vector((math.cos(az) * dist, math.sin(az) * dist, 0.0))
        d = Vector((math.cos(az) * lean, math.sin(az) * lean, 1))
        shard(b, p, d, r, h, [ICE, ICE_LT, SNOW], sides=4, bands=2, sink=0.03, jag=0.3, spin=az, dark=ICE_DK)
    if v == 0:
        b.loft([(0, 0, 0.0, 0, 0), (0, 0, 0.20, 0.105, 0.105), (0, 0, 0.44, 0, 0)], 'cyan', sides=5, caps=(False, False), mat='glow_cyan')
        block(0.3, 0.20, (0.19, 0.22, 0.44), 0.14, 0.2)
        block(1.9, 0.21, (0.20, 0.18, 0.30), -0.10, -0.3)
        block(3.4, 0.20, (0.18, 0.24, 0.52), 0.10, 0.25)
        block(4.9, 0.21, (0.20, 0.17, 0.24), -0.16, 0.5)
        b.box((0.03, 0.10, 0.50), (0.26, 0.16, 0.13), blockcol, rot=Rz(1.0) @ Ry(0.35), taper=(0.8, 0.8), mat='gloss')
        icicle(1.1, 0.27, 0.42, 0.25)
        icicle(2.7, 0.27, 0.56, 0.2)
        icicle(4.2, 0.28, 0.36, 0.3)
        icicle(5.7, 0.27, 0.30, 0.35)
    else:
        b.loft([(0.05, 0, 0.0, 0, 0), (0.05, 0, 0.17, 0.13, 0.12), (0.05, 0, 0.36, 0, 0)], 'cyan', sides=6, caps=(False, False), mat='glow_cyan')
        block(3.2, 0.17, (0.20, 0.40, 0.62), 0.30, 0.0, slant=(0.05, 0.04))
        block(0.9, 0.24, (0.18, 0.20, 0.22), -0.12, 0.4)
        block(5.5, 0.23, (0.17, 0.19, 0.30), -0.10, -0.3)
        for i, (az, h) in enumerate(((1.9, 0.50), (2.5, 0.68), (4.1, 0.44), (4.7, 0.30), (0.1, 0.26), (0.5, 0.36))):
            icicle(az, 0.25 if i < 4 else 0.29, h, 0.12 + 0.05 * (i % 3), 0.05)


def cryo(b, v):
    """Tall straight six-sided columns with flat or chisel tops, frosted at the foot."""
    b.rock((0, 0, 0.02), ((0.40, 0.34, 0.12), (0.36, 0.40, 0.11))[v], npts=8, flat=0.5, side=SNOW_DK, top=SNOW, under=ICE_DK)
    shades = (CRYO_A, CRYO_B, CRYO_C, CRYO_B, CRYO_A, CRYO_C)

    def prism(x, y, r, h, top, spin=0.0, lean=(0, 0), frost=True, z=-0.04):
        rings = [(0, 0, 0, r * 1.10, r * 1.10)]
        if frost:
            rings.append((0, 0, h * 0.15, r, r))
        rings.append((0, 0, h, r, r))
        nb = len(rings) - 1
        if top == 'chisel':
            rings.append((r * 0.62, 0, h + r * 1.25, 0, 0))
        else:
            rings.append((0, 0, h + r * 0.22, r * 0.72, r * 0.72))

        def band(i, k):
            if frost and i == 0:
                return (SNOW, SNOW_DK)[k % 2]
            return shades[(k + int(spin * 3)) % 6] if i < nb else 'cyan'
        m = along((x, y, z), (lean[0], lean[1], 1), spin)
        part = b.loft(rings, 'cyan', sides=6, caps=(False, top != 'chisel'), band=band, mat='gloss', m=m)
        ztop = (m @ Vector((0, 0, h))).z
        b.paint(part.where(lambda f: f.calc_center_median().z > ztop + 0.004), 'cyan', 'glow_cyan')
    if v == 0:
        prism(0.02, 0.03, 0.150, 1.17, 'chisel', spin=0.3)
        prism(-0.20, -0.10, 0.115, 0.92, 'flat', spin=1.0, lean=(-0.04, -0.02))
        prism(0.19, -0.13, 0.095, 0.62, 'chisel', spin=2.6, lean=(0.05, -0.03), frost=False)
        prism(0.09, 0.19, 0.075, 0.36, 'flat', spin=0.8, lean=(0.03, 0.08), frost=False)
        prism(-0.11, 0.12, 0.065, 0.26, 'flat', spin=2.0, lean=(-0.08, 0.06), frost=False)
    else:
        prism(-0.11, 0.0, 0.135, 1.33, 'flat', spin=0.5)
        prism(0.13, 0.05, 0.125, 1.08, 'flat', spin=1.6, lean=(0.02, 0.0))
        prism(0.03, -0.16, 0.085, 0.50, 'chisel', spin=4.7, lean=(0.0, -0.06), frost=False)
        prism(-0.10, 0.24, 0.075, 0.34, 'flat', spin=0.2, lean=(-0.04, 0.08), frost=False)
        prism(0.20, 0.10, 0.07, 0.46, 'chisel', spin=3.0, lean=(0.75, 0.45), frost=False, z=0.03)


def ironice(b, v):
    """Rusty iron nodules and veins half buried in a cracked block of ice."""
    sx, sy, sz = ((0.46, 0.38, 0.40), (0.38, 0.48, 0.30))[v]
    ice = dict(side=ICE, top=ICE_LT, under=ICE_DK, mat='gloss')
    main = b.rock((0, 0, sz * 0.5 - 0.04), (sx, sy, sz), npts=(13, 12)[v], flat=0.5, **ice)
    if v == 0:
        b.rock((0.27, 0.10, 0.09), (0.26, 0.24, 0.26), npts=9, flat=0.5, **ice)
        b.rock((-0.24, -0.13, 0.06), (0.20, 0.18, 0.20), npts=8, flat=0.5, **ice)
    else:
        b.rock((-0.10, -0.40, 0.07), (0.30, 0.22, 0.22), npts=9, flat=0.5, **ice)
        b.rock((0.30, 0.26, 0.05), (0.20, 0.22, 0.18), npts=8, flat=0.5, **ice)
    cands = sorted((f for f in main.faces if f.normal.z > -0.05 and f.calc_center_median().z > 0.10),
                   key=lambda f: -f.calc_area() * (1.3 if f.normal.y < 0 else 1.0))
    picked = []
    for f in cands:
        cc = f.calc_center_median()
        if all((cc - p[0]).length > sx * 0.62 for p in picked):
            picked.append((cc.copy(), f.normal.copy(), f))
        if len(picked) == (4, 3)[v]:
            break
    rng = b.rng
    used = {p[2] for p in picked}
    for i, (cc, n, f) in enumerate(picked):
        r = (0.125, 0.105, 0.115, 0.095)[i] * (1.0, 1.25)[v]
        b.rock(cc + n * r * 0.15, (r * 1.2, r, r * 0.9), npts=8, flat=0.9, side=(RUST, IRON, RUST, RUST)[i], top=(RUST_LT, RUST, RUST_LT, RUST)[i], under=IRON,
               m=None)
        # a vein runs from the nodule over the edge to a neighbouring face
        nb = [g for e in f.edges for g in e.link_faces if g is not f and g not in used and g in main.faces]
        if nb and i < 3:
            g = max(nb, key=lambda g_: g_.calc_area())
            used.add(g)
            p1 = g.calc_center_median() + g.normal * 0.025
            beam(b, cc + n * 0.025, p1, (0.10, 0.08), (IRON, RUST, IRON)[i], ext=0.04)
    # cracks: dark blue lines across other faces
    others = sorted((f for f in main.faces if f not in used and f.normal.z > 0.0), key=lambda f: -f.calc_area())[:2]
    for f in others:
        e = max(f.edges, key=lambda e_: e_.calc_length())
        mid = (e.verts[0].co + e.verts[1].co) / 2
        cc = f.calc_center_median()
        far = max((vv.co for vv in f.verts), key=lambda p: (p - mid).length)
        beam(b, mid.lerp(cc, 0.1) + f.normal * 0.004, far.lerp(cc, 0.15) + f.normal * 0.004, (0.03, 0.03), ICE_CORE, ext=0.0)


# ---------------------------------------------------------------- scenery

def icespire(b, v):
    """Jagged leaning ice shards: pale blue, white tops, darker blue showing on every other face."""
    H = (1.5, 2.6, 4.0)[v]
    cols = [ICE_DK, ICE, ICE_LT, SNOW]

    def spire(x, y, h, lean, r, sides=5, bands=3, jag=0.45, spin=0.0):
        d = Vector((lean[0], lean[1], 1))
        L = h * d.length
        shard(b, (x, y, 0), d, r, L, cols if bands == 3 else [ICE, ICE_LT, SNOW], sides=sides, bands=bands, sink=0.05 * d.length + r * abs(d.length - 1) + 0.0,
              jag=jag, spin=spin, dark=ICE_CORE)
    k = H / 1.5
    b.rock((0, 0, 0.02), (0.42 * k ** 0.7, 0.36 * k ** 0.7, 0.14 * k ** 0.5), npts=10, flat=0.45, side=SNOW_DK, top=SNOW, under=ICE_DK, mat='gloss')
    if v == 0:
        spire(0.0, 0.0, 1.5, (0.22, 0.05), 0.20, spin=0.4)
        spire(-0.22, 0.10, 0.85, (-0.30, 0.12), 0.13, sides=4, bands=2, spin=1.0)
        spire(0.20, -0.16, 0.62, (0.38, -0.25), 0.11, sides=4, bands=2, spin=2.0)
        spire(-0.05, -0.24, 0.45, (-0.10, -0.45), 0.10, sides=4, bands=2, spin=0.2)
    elif v == 1:
        spire(-0.12, 0.0, 2.6, (-0.16, 0.06), 0.30, spin=0.9)
        spire(0.22, 0.05, 1.75, (0.34, -0.06), 0.24, spin=0.2)
        spire(-0.42, -0.20, 0.95, (-0.45, -0.20), 0.15, sides=4, bands=2, spin=0.5)
        spire(0.10, 0.36, 0.80, (0.05, 0.42), 0.14, sides=4, bands=2, spin=1.3)
        spire(0.24, -0.20, 0.60, (0.30, -0.40), 0.13, sides=4, bands=2, spin=2.2)
    else:
        spire(0.0, 0.0, 4.0, (0.17, 0.07), 0.46, sides=6, spin=0.3, jag=0.5)
        spire(-0.42, 0.18, 2.5, (-0.24, 0.10), 0.32, spin=1.1)
        spire(0.48, -0.20, 1.5, (0.36, -0.20), 0.22, sides=4, bands=2, spin=0.6)
        spire(0.05, 0.55, 1.2, (0.05, 0.40), 0.20, sides=4, bands=2, spin=1.9)
        spire(-0.36, -0.46, 0.9, (-0.30, -0.42), 0.18, sides=4, bands=2, spin=0.1)
        # a broken spur that sticks out of the big shard part-way up
        shard(b, (0.22, 0.10, 1.45), (0.75, -0.25, 0.55), 0.20, 1.0, [ICE, ICE_LT, SNOW], sides=4, bands=2, sink=0.25, jag=0.3, dark=ICE_CORE)


def frostgrass(b, v):
    """Brittle frozen grass: a low star of spikes, tall reeds with seed heads, a wind-bent clump."""
    cols = [ICE_DK, '#CFE4FA', SNOW]
    if v == 0:
        for i in range(5):
            az = 0.3 + i * 1.257
            d = polar(az, (0.55, 0.85, 0.45, 1.0, 0.65)[i])
            shard(b, (0, 0, 0), d, 0.034, (0.27, 0.25, 0.24, 0.26, 0.22)[i], cols, sides=3, bands=2, sink=0.04, jag=0.7, spin=az, mat='matte')
    elif v == 1:
        for i, (az, el, h) in enumerate(((0.4, 1.38, 0.50), (2.6, 1.30, 0.40))):
            m = along((0, 0, 0), polar(az, el), az)
            b.loft([(0, 0, -0.04, 0.03, 0.03), (0, 0, h * 0.68, 0.022, 0.022), (0, 0, h * 0.74, 0.05, 0.05), (0, 0, h, 0, 0)],
                   SNOW, sides=3, caps=(False, False), band=lambda i_, k: (ICE_DK, '#CFE4FA', SNOW)[i_], mat='matte', m=m)
        for i, (az, el, h) in enumerate(((4.6, 1.05, 0.30), (1.5, 0.95, 0.24), (5.6, 0.80, 0.20))):
            shard(b, (0, 0, 0), polar(az, el), 0.03, h, [ICE_DK, SNOW], sides=3, bands=1, sink=0.04, spin=az, mat='matte')
    else:
        for i in range(6):
            az = -0.9 + i * 0.36 + (0.1 if i % 2 else 0)
            d = polar(az, (0.95, 0.70, 1.10, 0.60, 0.90, 0.50)[i])
            shard(b, (0, 0, 0), d, 0.04, (0.36, 0.30, 0.38, 0.26, 0.33, 0.22)[i], cols, sides=3, bands=2, sink=0.04, jag=1.0, squash=0.45,
                  spin=az * 0.5, mat='matte')


def mound(b, v):
    """Where a predator lies buried: a ring of pushed-up slabs round a sunken centre with a glowing seam."""
    slabcol = lambda f: SNOW if f.normal.z > 0.55 else (ICE if f.normal.z > -0.2 else ICE_DK)
    b.loft([(0, 0, 0.16, 0.47, 0.47), (0.03, -0.02, 0.10, 0, 0)], SNOW_DK, sides=7, caps=(False, False))
    n = 7
    for i in range(n):
        a = 0.2 + 6.283 * i / n + (0.08, -0.06, 0.05, 0.0, -0.08, 0.07, 0.0)[i]
        tilt = (0.42, 0.62, 0.36, 0.70, 0.45, 0.55, 0.38)[i]
        rad = (0.44, 0.50, 0.42, 0.52, 0.46, 0.48, 0.40)[i]
        dist = 0.53 + (0.02, -0.02, 0.03, 0.0, -0.03, 0.02, 0.0)[i]
        zc = 0.10 + 0.5 * rad * math.sin(tilt) - 0.085
        b.box((math.cos(a) * dist, math.sin(a) * dist, zc), (rad, (0.52, 0.46, 0.54, 0.48, 0.50, 0.46, 0.56)[i], 0.14), slabcol,
              rot=Rz(a + (0.12, -0.15, 0.1, 0.2, -0.1, 0.0, 0.15)[i]) @ Ry(tilt), taper=(0.8, 0.84), slant=(0.02, 0.0))
    pts = ((-0.31, 0.07), (-0.07, -0.07), (0.09, 0.07), (0.31, -0.05))
    cone = lambda x, y: 0.10 + 0.06 * math.hypot(x - 0.03, y + 0.02) / 0.47
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        beam(b, (x0, y0, cone(x0, y0) - 0.012), (x1, y1, cone(x1, y1) - 0.012), (0.06, 0.05), 'cyan', ext=0.015, mat='glow_cyan')
    b.rock((0.14, -0.20, 0.13), (0.10, 0.08, 0.07), npts=6, flat=0.6, side=ICE, top=SNOW, under=ICE_DK)


HARVEST = {'lichen': lichen, 'snowberry': snowberry, 'icemelt': icemelt, 'cryo': cryo, 'ironice': ironice}
MODELS = []   # name, fn, variant, budget, shade settings
for nm, fn in HARVEST.items():
    for v in range(2):
        MODELS.append(('%s_%d' % (nm, v), fn, v, 160, dict(ao=0.6, fade=0.18, ao_dist=0.3)))
for v in range(3):
    MODELS.append(('icespire_%d' % v, icespire, v, 200, dict(ao=0.6, fade=0.2, ao_dist=0.6)))
for v in range(3):
    MODELS.append(('frostgrass_%d' % v, frostgrass, v, 60, dict(ao=0.5, fade=0.0, ao_dist=0.2)))
MODELS.append(('mound_0', mound, 0, 140, dict(ao=0.65, fade=0.15, ao_dist=0.35)))


def build(coll, idx):
    name, fn, v, budget, shade_kw = MODELS[idx]
    b = kit.Builder(name, seed=300 + idx * 7 + v * 13)
    fn(b, v)
    for vert in b.bm.verts:              # flat cut 5 cm under the ground
        vert.co.z = max(vert.co.z, -0.05)
    return b.finish(coll, **shade_kw)


def ice_floor(coll, radius=16, seed=5):
    b = kit.Builder('Floor', seed)
    rng, bm, n = b.rng, b.bm, 26
    grid = [[bm.verts.new(((i - n / 2) * radius * 2 / n + rng.uniform(-.25, .25),
                           (j - n / 2) * radius * 2 / n + rng.uniform(-.25, .25), 0)) for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                f = bm.faces.new(tri)
                cen = f.calc_center_median()
                k = 0.5 + 0.5 * math.sin(cen.x * 0.35 + 1.3) * math.cos(cen.y * 0.28)
                b.paint([f], mix(FLOOR, FLOOR_LT, k * 0.35 + rng.uniform(0, 0.2)), 'matte')
    return b.finish(coll, shade=False)


def frost_stage(coll):
    """kit.stage lighting with this planet's deep blue sky, blue haze and a cold ground bounce."""
    kit.stage(coll, mist=(60, 400), moons=False)
    scene = bpy.context.scene
    for node in scene.world.node_tree.nodes:
        if node.type == 'VALTORGB':
            for el, hx in zip(node.color_ramp.elements, ('#A9CBF2', '#6E9FE0', '#3560B8', '#16307A')):
                el.color = (*kit.lin(hx), 1)
    for node in scene.node_tree.nodes:
        if node.type == 'MIX_RGB' and node.blend_type == 'MULTIPLY':
            node.inputs[1].default_value = (*kit.lin('#9CC2F0'), 1)
    bo = bpy.data.objects.get('Bounce')
    if bo:
        bo.data.color = (0.62, 0.80, 1.0)


def cam_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def render_icon(coll, ob, path):
    """Variant alone on a transparent background, three-quarter view, filling about 80% of a 256 px frame."""
    scene = bpy.context.scene
    cam = kit.camera(coll, cam_dir(32, 24) * 10, (0, 0, 0), lens=50)
    cam.data.type = 'ORTHO'
    bpy.context.view_layer.update()
    mw = cam.matrix_world
    right, up, back = (mw.to_3x3() @ Vector(a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    xs = [v.co.dot(right) for v in ob.data.vertices]
    ys = [v.co.dot(up) for v in ob.data.vertices]
    cam.location = right * (min(xs) + max(xs)) / 2 + up * (min(ys) + max(ys)) / 2 + back * 10
    cam.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) / 0.8
    key = bpy.data.lights.new('IconFill', 'SUN')
    key.energy, key.color = 1.6, (1.0, 0.97, 0.92)
    ko = bpy.data.objects.new('IconFill', key)
    coll.objects.link(ko)
    ko.rotation_euler = (-cam_dir(10, 40)).to_track_quat('-Z', 'Y').to_euler()
    key.use_shadow = False
    scene.use_nodes = False
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = 'RGBA'
    kit.render(path, res=(256, 256), samples=48)
    scene.use_nodes = True
    bpy.data.objects.remove(ko)
    bpy.data.objects.remove(cam)


results = []
for idx, (name, fn, v, budget, shade_kw) in enumerate(MODELS):
    if ONLY and name not in ONLY and name.rsplit('_', 1)[0] not in ONLY:
        continue
    coll = kit.clean_scene()
    ob = build(coll, idx)
    me = ob.data
    isl = integrity.islands_of(me)
    bad, co = integrity.floating(me, isl)
    nfloat = sum(len(c) for c in bad)
    used = {i for p in me.polygons for i in p.vertices}
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    for comp in bad:
        for i in comp:
            vs = {x for f in isl[i] for x in me.polygons[f].vertices}
            cen = sum((co[x] for x in vs), Vector()) / len(vs)
            print('  FLOATING part in %s: centre (%.2f, %.2f, %.2f), %d faces' % (name, cen.x, cen.y, cen.z, len(isl[i])))
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
    tris = kit.tri_count(ob)
    ok = tris <= budget and nfloat == 0 and len(me.vertices) == len(used) and len(me.materials) <= 3
    if ok and os.path.isdir(GAME_MODELS):
        shutil.copyfile(path, os.path.join(GAME_MODELS, name + '.glb'))
    rad_all = max(math.hypot(c.x, c.y) for c in co)
    rad_low = max(math.hypot(c.x, c.y) for c in co if c.z < 1.0)
    results.append('MODEL %-13s %3d tris (budget %d%s)  parts %2d  floating %d  loose verts %d  materials %d (%s)  '
                   'size %.2f x %.2f x %.2f  minz %.3f  radius %.2f (below 1 m: %.2f)  %s'
                   % (name, tris, budget, '' if tris <= budget else ' OVER', len(isl), nfloat, len(me.vertices) - len(used),
                      len(me.materials), ','.join(m.name for m in me.materials), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2],
                      rad_all, rad_low, 'copied' if ok else 'NOT COPIED'))
    if RENDERS:
        os.makedirs(RENDERS, exist_ok=True)
        frost_stage(coll)
        base = name.rsplit('_', 1)[0]
        if base in HARVEST and v == 0 and ok and os.path.isdir(GAME_ICONS):
            render_icon(coll, ob, os.path.join(GAME_ICONS, base + '.png'))
            results.append('ICON  %s' % os.path.join(GAME_ICONS, base + '.png'))
        ice_floor(coll)
        h = hi[2]
        span = max(hi[0] - lo[0], hi[1] - lo[1], h)
        tz, dist = h * 0.42, span * 2.3 + 0.9
        cam = kit.camera(coll, cam_dir(32, 18) * dist + Vector((0, 0, tz)), (0, 0, tz), lens=50)
        kit.render(os.path.join(RENDERS, name + '.png'), res=(560, 560), samples=24)

if RENDERS and not ONLY:
    # everything together: close line-up, and the same from 15 m
    coll = kit.clean_scene()
    xh, xs = -4.2, -6.0
    for idx, (name, fn, v, budget, shade_kw) in enumerate(MODELS):
        ob = build(coll, idx)
        base = name.rsplit('_', 1)[0]
        if base in HARVEST:
            ob.location = (xh, -1.2, 0)
            xh += 0.95
        elif base == 'frostgrass':
            ob.location = (-4.4 + v * 0.8, -2.4, 0)
        else:
            ob.location = (xs, 1.6, 0)
            xs += (1.6, 2.2, 3.2, 3.0)[min(v, 3) if base == 'icespire' else 3]
    frost_stage(coll)
    ice_floor(coll)
    cam = kit.camera(coll, (0.0, -14.0, 3.2), (-0.3, 0.0, 0.9), lens=35)
    kit.render(os.path.join(RENDERS, 'lineup.png'), res=(1800, 800), samples=32)
    cam.location = (0.0, -17.0, 1.7)
    kit.look_at(cam, (-0.3, 0, 1.2))
    cam.data.lens = 35
    kit.render(os.path.join(RENDERS, 'lineup_15m.png'), res=(1800, 800), samples=32)
for r in results:
    print(r)
