# Draws the extra watch pictures for the help guides (images/guide/*.png) from the screens that
# tools/guide_screens.mjs records on the simulated watch, in the same Bip 6 frame as the README
# pictures of the watch-zepp repo (its tools/readme_art.py). Needs the watch repo next to this one
# (../Uhr) with its node modules installed, or another copy of it in PP_WATCH (for example a
# worktree at the version in the store).
# Usage: python3 tools/guide_art.py [en|de|es|fr|it]
# English goes to images/guide/. Another language goes to images/<lang>/, together with the pictures
# that English takes from the watch repo's README (start, options, serve, match, training and the
# racket spin), so the translated pages (tools/i18n.py) show the watch in their language.
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WATCH = os.environ.get('PP_WATCH') or os.path.join(HERE, '..', '..', 'Uhr')
LANG = sys.argv[1] if len(sys.argv) > 1 else 'en'
IMAGES = os.path.join(HERE, '..', 'images')
OUT = os.path.join(IMAGES, 'guide') if LANG == 'en' else os.path.join(IMAGES, LANG, 'guide')
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(WATCH, 'tools'))
import readme_art  # noqa: E402
from readme_art import draw_screen, watch, roboto, rgb  # noqa: E402

# readme_art draws every text on one line; text_style 1 (wrap) breaks it into lines that fit the
# box, centered as a block in its height.
_one_line = readme_art.draw_text
def draw_text(d, p, color):
    if p.get('text_style') != 1 or not p.get('text'):
        return _one_line(d, p, color)
    f = roboto(p.get('text_size', 24))
    lines, line = [], ''
    for word in str(p['text']).split():
        test = (line + ' ' + word).strip()
        if line and d.textlength(test, font=f) > p['w']:
            lines.append(line)
            line = word
        else:
            line = test
    lines.append(line)
    step = p.get('text_size', 24) * 1.3
    top = p['y'] + p['h'] / 2 - step * len(lines) / 2
    for i, ln in enumerate(lines):
        _one_line(d, {**p, 'text': ln, 'y': top + i * step, 'h': step}, color)
readme_art.draw_text = draw_text

rec = subprocess.run(['node', '--import', './test/mock/setup.mjs', os.path.join(HERE, 'guide_screens.mjs'), LANG],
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
names = screens['options']['heads']
heads = {wd['props']['text']: wd['props']['y'] for wd in opts if wd['type'] == 'TEXT' and wd['props'].get('text') in names.values()}
for key, head in (('options-teams', 'secTeams'), ('options-match', 'secMatch'), ('options-general', 'secGeneral')):
    dy = heads[names[head]] - 30
    body = [wd for wd in shifted(opts, dy) if (wd['props'].get('y', wd['props'].get('center_y', 0)) >= 10)]
    save(key, draw_screen(body))

# The README pictures of the watch repo in this language: the screens of its tools/screens.mjs and
# the racket spin of tools/serve_spin.mjs (which is English only, so it runs from a copy with the
# language set). English keeps the README files as they are.
if LANG != 'en':
    rec = subprocess.run(['node', '--import', './test/mock/setup.mjs', 'tools/screens.mjs', LANG], cwd=WATCH,
                         capture_output=True, text=True, check=True)
    for name, widgets in json.loads(rec.stdout).items():
        save(name, draw_screen(widgets))
    watch(draw_screen(json.loads(rec.stdout)['match'])).save(os.path.join(IMAGES, LANG, 'match.png'), optimize=True)
    code = {'es': 3, 'fr': 6, 'de': 7, 'it': 10}[LANG]
    src = open(os.path.join(WATCH, 'tools', 'serve_spin.mjs'), encoding='utf-8').read()
    src = re.sub(r"from '\.\./", "from '" + os.path.abspath(WATCH) + "/", src)
    src = src.replace('w.zos.language = 2', 'w.zos.language = %d' % code)
    # its buttons and the result line in this language
    src = src.replace("import { Watch }", "import { STRINGS } from '%s/locales/index.js'\nconst T = STRINGS.%s\nimport { Watch }"
                      % (os.path.abspath(WATCH), LANG), 1)
    for en, key in (("'New match'", 'T.newGame'), ("'Random'", 'T.random'), ("'Spin'", 'T.spin'),
                    ("'Serve: GREEN'", "T.serveFor.replace('{name}', T.green.toUpperCase())")):
        src = src.replace(en, key)
    with tempfile.NamedTemporaryFile('w', suffix='.mjs', dir=HERE, delete=False) as f:
        f.write(src)
    try:
        spin = subprocess.run(['node', '--import', './test/mock/setup.mjs', f.name], cwd=WATCH,
                              capture_output=True, text=True, check=True)
    finally:
        os.unlink(f.name)
    frames, ms = [], []
    for fr in json.loads(spin.stdout):
        screen = draw_screen(fr['widgets'])
        frames.append(watch(screen, 0.8))
        ms.append(fr['ms'])
        if fr['tap']:
            frames.append(watch(readme_art.tap(screen, *fr['tap']), 0.8))
            ms.append(260)
    frames[0].save(os.path.join(IMAGES, LANG, 'serve-spin.webp'), save_all=True, append_images=frames[1:],
                   duration=ms, loop=0, quality=90, method=6)
