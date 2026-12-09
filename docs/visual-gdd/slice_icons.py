"""Cut the 30 icons out of ref/icons.png into transparent PNGs for the game."""
from PIL import Image, ImageDraw
NAMES = ['oxygen', 'food_ration', 'water_drop', 'medkit', 'temperature', 'energy',
         'oxy', 'food', 'water', 'crystal', 'stone', 'ore',
         'fuel', 'credits', 'pickaxe', 'scanner', 'blaster', 'knife',
         'backpack', 'build', 'craft', 'map', 'trade', 'alliance',
         'war', 'shield', 'checkpoint', 'rover', 'rocket', 'settings']
COLS = [(72, 304), (322, 542), (558, 762), (780, 1007), (1025, 1231), (1248, 1464)]
ROWS = [(15, 212), (224, 404), (416, 598), (608, 786), (798, 998)]
src = Image.open('ref/icons.png').convert('RGB')
sheet = Image.new('RGBA', (6 * 132, 5 * 132), (40, 44, 60, 255))
for r, (y0, y1) in enumerate(ROWS):
    for c, (x0, x1) in enumerate(COLS):
        tile = src.crop((x0 + 14, y0 + 10, x1 - 14, y1 - 46)).convert('RGBA')
        w, h = tile.size
        key = (255, 0, 255, 255)
        for seed in [(1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2), (w // 2, 1), (1, h // 2), (w - 2, h // 2), (w // 2, h - 2)]:
            if tile.getpixel(seed) != key:
                ImageDraw.floodfill(tile, seed, key, thresh=46)
        px = tile.load()
        for y in range(h):
            for x in range(w):
                if px[x, y] == key:
                    px[x, y] = (0, 0, 0, 0)
        box = tile.getbbox()
        tile = tile.crop(box)
        side = max(tile.size)
        out = Image.new('RGBA', (side, side), (0, 0, 0, 0))
        out.paste(tile, ((side - tile.width) // 2, (side - tile.height) // 2))
        out = out.resize((128, 128), Image.LANCZOS)
        name = NAMES[r * 6 + c]
        out.save('../../game/public/icons/%s.png' % name)
        sheet.alpha_composite(out, (c * 132 + 2, r * 132 + 2))
sheet.convert('RGB').save('ref/icons_cut_preview.png')
print('cut', len(NAMES))
