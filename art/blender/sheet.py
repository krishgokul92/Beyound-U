# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
import sys
from PIL import Image
out, *ins = sys.argv[1:]
ims = [Image.open(p).convert('RGB') for p in ins]
h = max(i.height for i in ims)
ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
W = sum(i.width for i in ims)
sheet = Image.new('RGB', (W, h))
x = 0
for i in ims:
    sheet.paste(i, (x, 0)); x += i.width
if W > 2400:
    sheet = sheet.resize((2400, int(h * 2400 / W)))
sheet.save(out)
