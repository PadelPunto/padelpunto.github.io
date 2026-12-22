# Draws the match screen for the photographed watch on the start page: the bare display at twice the
# watch resolution, without case or reflection (the photo brings its own).
# English goes to images/watch-screen.png, the others to images/<lang>/watch-screen.png.
# Needs the watch repo next to this one (../Uhr), or a copy at the store version in PP_WATCH.
# Usage: python3 tools/hero_art.py
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
WATCH = os.path.abspath(os.environ.get('PP_WATCH') or os.path.join(HERE, '..', '..', 'Uhr'))
IMAGES = os.path.join(HERE, '..', 'images')
sys.path.insert(0, os.path.join(WATCH, 'tools'))
from readme_art import ASSETS, draw_text, rgb  # noqa: E402

WIDTH, HEIGHT, RADIUS = 390, 450, 58
OUT_SCALE, DRAW_SCALE = 2, 8  # drawn large, scaled down for smooth corners
LENGTHS = ('x', 'y', 'w', 'h', 'radius', 'text_size', 'center_x', 'center_y')


def draw(widgets):
    k = DRAW_SCALE
    img = Image.new('RGBA', (WIDTH * k, HEIGHT * k), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for widget in widgets:
        kind = widget['type']
        p = {key: value * k if key in LENGTHS and value is not None else value for key, value in widget['props'].items()}
        x, y, w, h = (p.get(key, 0) for key in 'xywh')
        box = [x, y, x + w - 1, y + h - 1]
        if kind == 'FILL_RECT':
            d.rounded_rectangle(box, radius=p.get('radius', 0), fill=rgb(p['color']))
        elif kind == 'TEXT':
            draw_text(d, p, p.get('color', 0xffffff))
        elif kind == 'CIRCLE':
            cx, cy, r = p['center_x'], p['center_y'], p['radius']
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb(p['color']))
        elif kind == 'BUTTON' and p.get('normal_src'):
            icon = Image.open(os.path.join(ASSETS, p['normal_src'])).convert('RGBA')
            img.alpha_composite(icon.resize((round(w), round(h)), Image.LANCZOS), (round(x), round(y)))
        elif kind == 'BUTTON':
            d.rounded_rectangle(box, radius=p.get('radius', 0), fill=rgb(p['normal_color']))
            draw_text(d, p, p.get('color', 0xffffff))
        elif kind == 'IMG':
            icon = Image.open(os.path.join(ASSETS, p['src'])).convert('RGBA')
            img.alpha_composite(icon.resize((round(w), round(h)), Image.LANCZOS), (round(x), round(y)))
    mask = Image.new('L', img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=RADIUS * k, fill=255)
    out = Image.new('RGB', img.size, (0, 0, 0))
    out.paste(img, mask=mask)
    return out.resize((WIDTH * OUT_SCALE, HEIGHT * OUT_SCALE), Image.LANCZOS)


for lang in ('en', 'de', 'es', 'fr', 'it'):
    args = [] if lang == 'en' else [lang]
    rec = subprocess.run(['node', '--import', './test/mock/setup.mjs', 'tools/screens.mjs', *args], cwd=WATCH,
                         capture_output=True, text=True, check=True)
    folder = IMAGES if lang == 'en' else os.path.join(IMAGES, lang)
    draw(json.loads(rec.stdout)['match']).save(os.path.join(folder, 'watch-screen.png'), optimize=True)
