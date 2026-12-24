# Draws the picture that messengers and social networks show for a shared link (images/share.jpg,
# 1200×630, linked by the "share" block of tools/i18n.py): name, address, tablet and watch. It is the same
# for all languages, so it carries no slogan; title and description come from the page.
# Needs the watch and Panel repos next to this one (../Uhr, ../Panel).
# Usage: python3 tools/share_art.py
import importlib.util
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
BASE = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(BASE, 'Uhr', 'tools'))
from logo import logo  # noqa: E402
from readme_art import BALL, BG, WHITE, court, font  # noqa: E402

spec = importlib.util.spec_from_file_location('panel_art', os.path.join(BASE, 'Panel', 'tools', 'readme_art.py'))
panel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel)

W, H = 1200, 630
img = Image.new('RGBA', (W, H), BG + (255,))
glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(glow)
d.ellipse([520, -60, 1260, 640], fill=(32, 78, 140, 150))
d.ellipse([-260, 420, 420, 900], fill=(212, 245, 60, 40))
img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
lines = court(W, H)
img.alpha_composite(lines, (W - lines.width if lines.width < W else 0, max(0, (H - lines.height) // 2)))

d = ImageDraw.Draw(img)
img.alpha_composite(logo(150), (60, 130))
d.text((70, 300), 'Padel Punto', font=font(80), fill=WHITE)
d.text((72, 412), 'padelpunto.github.io', font=font(32, 'Medium'), fill=BALL)
panel.place(img, panel.tablet('banner', 560), 600, 90, angle=-4)
watch = Image.open(panel.WATCH).convert('RGBA')
watch = watch.resize((round(watch.width * 0.47), round(watch.height * 0.47)), Image.LANCZOS)
panel.place(img, watch, 570, 335, angle=7)
out = os.path.join(ROOT, 'images', 'share.jpg')
img.convert('RGB').save(out, quality=88, optimize=True)
print(out, os.path.getsize(out) // 1024, 'KB')
