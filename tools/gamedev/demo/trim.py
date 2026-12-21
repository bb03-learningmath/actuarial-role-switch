import sys
from PIL import Image, ImageChops
for f in sys.argv[1:]:
    im = Image.open(f).convert("RGB"); bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).point(lambda v: 255 if v > 12 else 0).getbbox()
    if box:
        x0, y0, x1, y1 = box; im.crop((max(0, x0 - 16), max(0, y0 - 16), min(im.width, x1 + 16), min(im.height, y1 + 16))).save(f)
