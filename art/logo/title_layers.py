# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""The layers of the living title screen (game/src/render/titlescene.js), made from two pictures.

Run from the repository root: python art/logo/title_layers.py [folder for check pictures]
Needs opencv and numpy. Reads art/logo/title-screen.png (the title screen) and art/logo/title-sky.png (the same scene
without the logo and lettering, lined up with it), and writes to game/public/title/:
  back.webp   the scene without the logo
  logo.webp   the logo and lettering, lifted off: what they add to the scene (top half) and how solid they are (bottom half)
  masks.webp  what moves and how, four pictures of grey in two halves:
              top     red: smoke   green: fire    blue: clouds
              bottom  red: depth   green: plants  blue: what glows (teal and amber)
  near.webp   red: what stands in front of the mist   green: water   blue: the astronaut
"""
import pathlib
import sys

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC, OUT = ROOT / 'art' / 'logo', ROOT / 'game' / 'public' / 'title'
W, H = 1536, 1024
LOGO = (280, 8, 1290, 400)                       # x0, y0, x1, y1 of the part of the picture the logo and lettering are in


def load(name):
    return cv2.imread(str(SRC / name)).astype(np.float32) / 255      # blue, green, red


def soft(m, s):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)


def step(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def poly(*points, feather=2.0):
    m = np.zeros((H, W), np.float32)
    cv2.fillPoly(m, [np.array(points, np.int32)], 1.0, cv2.LINE_AA)
    return soft(m, feather)


def lift_logo(full, back):
    """How solid the logo is (1: hides the sky), and the light it adds. solid * logo + (1 - solid) * sky + light gives the picture back."""
    b, g, r = full[..., 0], full[..., 1], full[..., 2]
    light, warm, diff = full.max(2), r - b, np.abs(full - back).max(2)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    emblem = poly((768, 18), (892, 84), (892, 222), (768, 288), (644, 222), (644, 84), feather=1) > .5
    shards = np.zeros((H, W), bool)
    for pts in [((647, 33), (694, 58), (712, 98), (688, 98), (660, 82)), ((887, 33), (872, 82), (838, 98), (824, 96), (840, 56)), ((650, 267), (661, 224), (692, 206), (712, 208), (698, 244)), ((885, 267), (838, 244), (824, 208), (846, 206), (874, 224))]:
        shards |= poly(*pts, feather=.6) > .5
    earth = (x - 766.5) ** 2 + (y - 152.5) ** 2 < 63.5 ** 2
    frame = emblem & (step(.07, .16, warm) > .5) & (light > .2) & (diff > .05)
    frame = cv2.morphologyEx(frame.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
    frame = cv2.morphologyEx(frame.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    solid = soft((frame | shards | earth).astype(np.float32), .9)
    band = (y > 284) & (y < 386) & (x > 296) & (x < 1268)
    letters = band * step(.55, .85, light) * step(.12, .3, diff)
    solid = np.maximum(solid, soft(letters, .6))
    far = cv2.distanceTransform((solid < .35).astype(np.uint8), cv2.DIST_L2, 5)
    halo = np.exp(-far / 13) * step(60, 30, far)                                  # the glow belongs to the logo only close to it; clouds further off do not
    added = np.maximum(0, full - (1 - solid)[..., None] * back)
    added = added * np.maximum(solid, halo)[..., None]
    return solid, added


def main():
    full, back = load('title-screen.png'), load('title-sky.png')
    b, g, r = back[..., 0], back[..., 1], back[..., 2]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    solid, added = lift_logo(full, back)

    # what stands in front, drawn round by hand; the astronaut is cut out by colour from a box
    cut = np.full((H, W), cv2.GC_BGD, np.uint8); cut[446:818, 412:576] = cv2.GC_PR_BGD
    for box in [(470, 455, 535, 500), (445, 510, 540, 590), (462, 600, 520, 690), (432, 700, 460, 800), (508, 700, 545, 800)]:
        cut[box[1]:box[3], box[0]:box[2]] = cv2.GC_FGD
    cv2.grabCut((back * 255).astype(np.uint8), cut, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    man = soft(((cut == cv2.GC_FGD) | (cut == cv2.GC_PR_FGD)).astype(np.float32), 1.2)
    pod = poly((0, 625), (20, 650), (28, 618), (75, 570), (58, 575), (62, 560), (85, 556), (58, 490), (74, 484), (102, 550), (150, 543), (235, 566), (290, 606), (350, 690), (375, 740), (372, 775), (0, 790), feather=1.5)
    caps = np.maximum(poly((1253, 538), (1280, 500), (1330, 468), (1395, 452), (1470, 458), (1536, 492), (1536, 528), (1468, 548), (1444, 570), (1438, 640), (1475, 690), (1380, 690), (1404, 640), (1400, 585), (1350, 552)),
                      poly((1216, 606), (1245, 583), (1290, 574), (1352, 592), (1335, 612), (1312, 622), (1308, 660), (1325, 700), (1290, 700), (1290, 650), (1268, 622)))
    ground = np.maximum.reduce([
        poly((0, 716), (130, 722), (300, 762), (415, 806), (560, 785), (640, 796), (690, 835), (760, 840), (860, 872), (905, 950), (1010, 975), (1180, 1000), (1190, 1024), (0, 1024)),
        poly((1060, 830), (1100, 800), (1130, 722), (1168, 778), (1250, 652), (1262, 760), (1335, 655), (1385, 690), (1480, 668), (1536, 630), (1536, 1024), (1180, 1024), (980, 945), (935, 880)),
        poly((0, 650), (15, 630), (30, 700), (0, 790))])
    near = np.clip(np.maximum.reduce([man, pod, caps, ground]), 0, 1)
    spires = np.maximum(poly((1062, 665), (1100, 572), (1115, 574), (1120, 630), (1158, 543), (1185, 548), (1212, 665)), poly((930, 782), (965, 708), (1000, 690), (1036, 656), (1052, 690), (1082, 782)))

    sky = np.clip(step(552, 492, y) - near - spires, 0, 1)                          # above the hills
    hard = (np.maximum(near, spires) > .12).astype(np.uint8)
    clear = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5)                         # how far the nearest solid thing is: what drifts must not reach it, or it carries a ghost of it along
    smoke = poly((118, 548), (92, 500), (70, 445), (0, 420), (0, 70), (50, 95), (100, 190), (165, 262), (235, 300), (300, 262), (385, 300), (520, 335), (655, 335), (662, 362), (560, 388), (430, 420), (335, 452), (262, 476), (238, 548), feather=15) * (1 - pod) * np.where(x < 112, np.clip(clear / 62, 0, 1), np.clip(clear / 26, .35, 1))
    warm = np.clip(r - b, 0, 1)
    flame = poly((168, 560), (150, 500), (205, 470), (262, 520), (246, 566), feather=7) * (1 - pod * .9) + poly((190, 588), (262, 590), (305, 650), (306, 698), (228, 686), (200, 650), feather=4)
    fire = np.clip(flame * step(.25, .7, warm + r * .3), 0, 1)
    clouds = np.clip(soft(step(.06, .3, warm), 7) * sky * (1 - np.clip(smoke * 1.6, 0, 1)) * np.clip(clear / 70, 0, 1), 0, 1)
    water = soft(step(.62, .84, warm) * step(.8, .97, r), 1.8) * poly((880, 612), (985, 612), (1000, 690), (960, 760), (860, 760), (735, 730), (735, 700), feather=8) * (1 - near)

    teal, amber = step(.10, .34, np.minimum(g, b) - r) * step(.35, .7, g), step(.5, .85, warm) * step(.75, .95, r) * (y > 690) * (x < 780)
    glow = soft(np.clip(teal * (y > 440) + amber, 0, 1), 1.6)
    leaves = step(.18, .34, r - np.maximum(g, b)) * step(.5, .3, g) * (x > 925) * (y > 780)
    stalks = np.maximum.reduce([poly((1365, 730), (1425, 725), (1432, 790), (1468, 900), (1430, 905), (1395, 800), feather=5), poly((1355, 800), (1398, 800), (1425, 880), (1400, 890), feather=5), poly((1437, 780), (1482, 780), (1478, 850), (1455, 890), feather=5), poly((1215, 890), (1310, 890), (1300, 985), (1240, 985), feather=6)])
    high = step(1010, 800, y)                                                       # still at the root, free at the tip
    plants = soft(cv2.dilate(np.maximum(soft(leaves, 2) > .25, stalks > .4).astype(np.float32), np.ones((13, 13), np.uint8)), 7) * high

    wide = lambda m: cv2.dilate(m.astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))       # a little past the outline: an edge moves with what it belongs to, and the sky beside it gives way
    depth = np.where(y < 600, .04 + .08 * step(540, 600, y), .12 + .6 * np.clip((y - 600) / 330, 0, 1))
    depth = np.maximum(depth, wide(spires) * .3)
    ground = wide(ground)
    for m, d in [(wide(caps), .62), (wide(pod), .6), (wide(man), .66)]:
        depth = depth * (1 - m) + np.maximum(depth, d) * m
    depth = depth * (1 - ground) + np.maximum(depth, np.clip(.62 + .38 * (y - 760) / 264, .62, 1)) * ground
    depth = soft(np.clip(depth, 0, 1), 8)

    OUT.mkdir(parents=True, exist_ok=True)
    byte = lambda v: (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)
    half = lambda *rgb: cv2.resize(byte(np.dstack(rgb[::-1])), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    x0, y0, x1, y1 = LOGO
    quality = lambda q: [cv2.IMWRITE_WEBP_QUALITY, q]
    cv2.imwrite(str(OUT / 'back.webp'), byte(back), quality(90))
    cv2.imwrite(str(OUT / 'logo.webp'), np.vstack([byte(added[y0:y1, x0:x1]), byte(np.repeat(solid[y0:y1, x0:x1, None], 3, 2))]), quality(93))
    cv2.imwrite(str(OUT / 'masks.webp'), np.vstack([half(smoke, fire, clouds), half(depth, plants, glow)]), quality(92))
    cv2.imwrite(str(OUT / 'near.webp'), half(near, water, soft(wide(man), 7)), quality(92))
    for f in sorted(OUT.glob('*.webp')):
        print(f'{f.name}: {f.stat().st_size // 1024} KB')
    print('the lifted logo over the scene, against the title screen: average difference %.1f of 255' % (np.abs(((1 - solid)[..., None] * back + added - full)[y0:y1, x0:x1]).mean() * 255))

    if len(sys.argv) > 1:                                                           # check pictures: each mask over the scene
        to = pathlib.Path(sys.argv[1]); tiles = []
        for name, m, c in [('smoke', smoke, (255, 120, 0)), ('fire', fire, (0, 255, 255)), ('clouds', clouds, (0, 255, 0)), ('near', near, (255, 0, 255)), ('water', water, (255, 255, 0)), ('glow', glow, (255, 255, 255)), ('plants', plants, (0, 255, 0)), ('astronaut', man, (0, 255, 255)), ('depth', None, None)]:
            t = np.dstack([depth] * 3) if m is None else back * (1 - m[..., None] * .75) + np.array(c, np.float32) / 255 * m[..., None] * .75
            t = cv2.resize(byte(t), (640, 427)); cv2.putText(t, name, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, .9, (255, 255, 255), 2, cv2.LINE_AA); tiles.append(t)
        cv2.imwrite(str(to / 'masks_check.jpg'), np.vstack([np.hstack(tiles[i:i + 3]) for i in (0, 3, 6)]))
        sky2 = np.zeros_like(back) + np.array([.35, .2, .1], np.float32)            # over a plain colour: what was really lifted off
        cv2.imwrite(str(to / 'logo_check.jpg'), np.vstack([byte(((1 - solid)[..., None] * k + added)[y0:y1, x0:x1]) for k in (back, sky2)]))


if __name__ == '__main__':
    main()
