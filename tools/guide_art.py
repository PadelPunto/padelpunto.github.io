# Draws the extra watch pictures for the help guides (images/guide/*.png) from the screens that
# tools/guide_screens.mjs records on the simulated watch, in the same Bip 6 frame as the README
# pictures of the watch-zepp repo (its tools/readme_art.py). Needs the watch repo next to this one
# (../Uhr) with its node modules installed.
# Usage: python3 tools/guide_art.py
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WATCH = os.path.join(HERE, '..', '..', 'Uhr')
OUT = os.path.join(HERE, '..', 'images', 'guide')
sys.path.insert(0, os.path.join(WATCH, 'tools'))
from readme_art import draw_screen, watch  # noqa: E402

rec = subprocess.run(['node', '--import', './test/mock/setup.mjs', os.path.join(HERE, 'guide_screens.mjs')],
                     cwd=WATCH, capture_output=True, text=True, check=True)
screens = json.loads(rec.stdout)

def shifted(widgets, dy):
    out = []
    for wd in widgets:
        p = dict(wd['props'])
        for k in ('y', 'center_y'):
            if k in p:
                p[k] -= dy
        out.append({'type': wd['type'], 'props': p})
    return out

def save(name, screen):
    watch(screen).save(os.path.join(OUT, f'{name}.png'), optimize=True)

for name, s in screens.items():
    if name != 'options':
        save(name, draw_screen(s['widgets']))

# The options page in parts, one per group, each starting just above its heading. The title bar
# (time, "Options") stays on top like on the watch, so only the list part is moved.
opts = screens['options']['widgets']
heads = {wd['props']['text']: wd['props']['y'] for wd in opts if wd['type'] == 'TEXT' and wd['props'].get('text') in
         ('RULES', 'TEAMS', 'IN THE MATCH', 'GENERAL', 'ABOUT PADEL PUNTO')}
print(heads)
for key, head in (('options-teams', 'TEAMS'), ('options-match', 'IN THE MATCH'), ('options-general', 'GENERAL')):
    dy = heads[head] - 30
    body = [wd for wd in shifted(opts, dy) if (wd['props'].get('y', wd['props'].get('center_y', 0)) >= 10)]
    save(key, draw_screen(body))
