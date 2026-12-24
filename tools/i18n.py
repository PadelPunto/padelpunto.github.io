# Builds the translated website (de/, es/, fr/, it/) from the English pages and i18n/<lang>.json.
#
# The English pages are the source. Every piece of text in them (a run of text with its inline tags
# like <b> or <a>, plus the attributes alt, placeholder, aria-label, title, content of the meta
# description and data-word / data-msg-*) is a "segment". i18n/<lang>.json maps each English segment
# to its translation, so the layout exists only once and a changed English text shows up as missing.
#
# Usage:
#   python3 tools/i18n.py check     list missing and unused translations, change nothing
#   python3 tools/i18n.py extract   add missing segments to i18n/<lang>.json (value null), drop unused
#   python3 tools/i18n.py build     write the language menu and the stylesheet version into the English
#                                   pages and build de/ es/ fr/ it/ (run it after css changes too)
# build stops with a list if a translation is missing.
import hashlib
import json
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PAGES = ['index.html', 'feedback.html', 'privacy.html',
         'help/first-steps.html', 'help/scoring.html', 'help/panel.html', 'help/faq.html']
# The languages of the watch app, English first (the source, served from the site root).
LANGS = {'en': 'English', 'de': 'Deutsch', 'es': 'Español', 'fr': 'Français', 'it': 'Italiano'}
MENU_LABEL = {'en': 'Language', 'de': 'Sprache', 'es': 'Idioma', 'fr': 'Langue', 'it': 'Lingua'}

# The texts of the spam check on the feedback page (ALTCHA widget, its "strings" attribute).
ALTCHA = {
    'de': {'label': 'Ich bin kein Roboter', 'verifying': 'Wird geprüft …', 'verified': 'Geprüft',
           'error': 'Prüfung fehlgeschlagen. Bitte später noch einmal.', 'expired': 'Prüfung abgelaufen. Bitte noch einmal.',
           'waitAlert': 'Wird geprüft … bitte kurz warten.'},
    'es': {'label': 'No soy un robot', 'verifying': 'Verificando …', 'verified': 'Verificado',
           'error': 'La verificación falló. Inténtalo más tarde.', 'expired': 'La verificación caducó. Inténtalo de nuevo.',
           'waitAlert': 'Verificando … espera un momento.'},
    'fr': {'label': 'Je ne suis pas un robot', 'verifying': 'Vérification …', 'verified': 'Vérifié',
           'error': 'La vérification a échoué. Réessaie plus tard.', 'expired': 'La vérification a expiré. Réessaie.',
           'waitAlert': 'Vérification … patiente un instant.'},
    'it': {'label': 'Non sono un robot', 'verifying': 'Verifica …', 'verified': 'Verificato',
           'error': 'Verifica non riuscita. Riprova più tardi.', 'expired': 'Verifica scaduta. Riprova.',
           'waitAlert': 'Verifica in corso … attendi un attimo.'},
}

INLINE = {'a', 'b', 'i', 'em', 'strong', 'span', 'kbd', 'code', 'br', 'small', 'sup', 'sub', 'abbr', 'wbr'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
SKIP = {'script', 'style', 'svg', 'iframe', 'textarea'}
ATTRS = {'alt', 'placeholder', 'aria-label', 'title', 'data-word'}
LETTER = re.compile(r'[^\W\d_]')


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


class Node:
    def __init__(self, tag, start, attrs=()):
        self.tag, self.start, self.end, self.attrs = tag, start, start, dict(attrs)
        self.inner_start = self.inner_end = start
        self.children = []


class Tree(HTMLParser):
    """A tree of the page with the source offsets of every element and text."""

    def __init__(self, src):
        super().__init__(convert_charrefs=False)
        self.src = src
        self.lines = [0]
        for m in re.finditer('\n', src):
            self.lines.append(m.end())
        self.root = Node('#root', 0)
        self.stack = [self.root]
        self.feed(src)
        self.close()

    def pos(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        start = self.pos()
        node = Node(tag, start, attrs)
        node.inner_start = node.end = start + len(self.get_starttag_text())
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        start = self.pos()
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                node = self.stack[i]
                node.inner_end = start
                node.end = self.src.index('>', start) + 1
                del self.stack[i:]
                return

    def _text(self, length):
        start = self.pos()
        node = Node('#text', start)
        node.end = start + length
        self.stack[-1].children.append(node)

    def handle_data(self, data):
        self._text(len(data))

    def handle_entityref(self, name):
        self._text(len(name) + 2)

    def handle_charref(self, name):
        self._text(len(name) + 3)


def is_inline(node):
    return node.tag == '#text' or (node.tag in INLINE and all(is_inline(c) for c in node.children))


def has_letters(src, node):
    return bool(LETTER.search(re.sub(r'<[^>]*>|&\w+;', '', src[node.start:node.end])))


def text_segments(src, node, out):
    """Runs of text and inline tags directly in node; a run that is a single inline element
    without text around it is entered instead, so a lone <a> keeps its href outside the text."""
    if node.tag in SKIP:
        return
    run = []

    def flush():
        while run and run[0].tag == '#text' and not src[run[0].start:run[0].end].strip():
            run.pop(0)
        while run and run[-1].tag == '#text' and not src[run[-1].start:run[-1].end].strip():
            run.pop()
        loose = [n for n in run if n.tag == '#text' and src[n.start:n.end].strip()]
        if run and not loose:
            # Only tags next to each other (a menu, buttons, chips): each one is its own text.
            for n in run:
                if n.tag != '#text':
                    text_segments(src, n, out)
        elif run and any(has_letters(src, n) for n in run):
            start, end = run[0].start, run[-1].end
            raw = src[start:end]
            lead = len(raw) - len(raw.lstrip())
            out.append((start + lead, start + len(raw.rstrip()), norm(raw)))
        run.clear()

    for child in node.children:
        if is_inline(child):
            run.append(child)
        else:
            flush()
            text_segments(src, child, out)
    flush()


def all_nodes(node):
    yield node
    for c in node.children:
        yield from all_nodes(c)


def attr_segments(src, tree, out):
    for node in all_nodes(tree.root):
        if node.tag.startswith('#'):
            continue
        tag_src = src[node.start:node.inner_start]
        for name, value in node.attrs.items():
            wanted = name in ATTRS or name.startswith('data-msg-') or (
                name == 'content' and node.attrs.get('name') == 'description')
            if not wanted or not value or not LETTER.search(value):
                continue
            m = re.search(r'\s%s="([^"]*)"' % re.escape(name), tag_src)
            if m:
                out.append((node.start + m.start(1), node.start + m.end(1), norm(m.group(1))))


def segments(src):
    tree = Tree(src)
    out = []
    text_segments(src, tree.root, out)
    attr_segments(src, tree, out)
    # The language menu is written by build() itself, with the languages in their own names.
    own = [m.span() for m in re.finditer(r'<!-- languages -->.*?<!-- /languages -->', src, re.S)]
    return sorted(s for s in out if not any(a <= s[0] < b for a, b in own))


# Bits the build writes itself, between marker comments, in the English pages too.
def block(src, name, content):
    pattern = re.compile(r'<!-- %s -->.*?<!-- /%s -->' % (name, name), re.S)
    if not pattern.search(src):
        raise SystemExit('marker <!-- %s --> missing' % name)
    return pattern.sub(lambda m: '<!-- %s -->%s<!-- /%s -->' % (name, content, name), src)


def href_to(page, lang, target_lang):
    """Relative link from page in lang to the same page in target_lang."""
    depth = page.count('/') + (lang != 'en')
    return '../' * depth + ('' if target_lang == 'en' else target_lang + '/') + page


def menu(page, lang):
    items = ''.join('<a href="%s" hreflang="%s" lang="%s"%s>%s</a>' % (
        href_to(page, lang, code), code, code, ' aria-current="true"' if code == lang else '', name)
        for code, name in LANGS.items())
    close = ("<script>document.addEventListener('click', (e) => { for (const d of document.querySelectorAll('details.lang[open]'))"
             " if (!d.contains(e.target)) d.open = false })</script>")
    return ('<details class="lang"><summary aria-label="%s">%s</summary><div>%s</div></details>%s'
            % (MENU_LABEL[lang], lang.upper(), items, close))


def alternates(page, lang):
    base = 'https://padelpunto.github.io/'
    links = ['<link rel="alternate" hreflang="%s" href="%s%s%s">' % (code, base, '' if code == 'en' else code + '/', page)
             for code in LANGS]
    links.append('<link rel="alternate" hreflang="x-default" href="%s%s">' % (base, page))
    return '\n' + '\n'.join(links) + '\n'


def share(src, page, lang):
    """What messengers show for a shared link: title and description of the page, one picture for all."""
    base = 'https://padelpunto.github.io/'
    title = re.search(r'<title>(.*?)</title>', src, re.S).group(1)
    about = re.search(r'<meta name="description" content="([^"]*)"', src).group(1)
    tags = [('type', 'website'), ('site_name', 'Padel Punto'), ('title', title.replace('"', '&quot;')), ('description', about),
            ('url', base + ('' if lang == 'en' else lang + '/') + re.sub(r'(^|/)index\.html$', r'\1', page)),
            ('image', base + 'images/share.jpg'), ('image:width', '1200'), ('image:height', '630'), ('image:alt', 'Padel Punto')]
    lines = ['<meta property="og:%s" content="%s">' % t for t in tags]
    return '\n' + '\n'.join(lines + ['<meta name="twitter:card" content="summary_large_image">']) + '\n'


def with_menus(src, page, lang):
    src = block(src, 'languages', menu(page, lang))
    src = block(src, 'share', share(src, page, lang))
    return block(src, 'alternates', alternates(page, lang))


def load(lang):
    path = os.path.join(ROOT, 'i18n', lang + '.json')
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}


def save(lang, table):
    os.makedirs(os.path.join(ROOT, 'i18n'), exist_ok=True)
    with open(os.path.join(ROOT, 'i18n', lang + '.json'), 'w', encoding='utf-8') as f:
        json.dump(table, f, ensure_ascii=False, indent=1)
        f.write('\n')


def english():
    return {page: open(os.path.join(ROOT, page), encoding='utf-8').read() for page in PAGES}


def wanted_keys():
    keys = []
    for page, src in english().items():
        for _, _, key in segments(src):
            if key not in keys:
                keys.append(key)
    return keys


def fix_url(url, page, lang):
    """Links in a page moved one folder down into lang/: other pages stay relative, files of the
    site (css, fonts, images, panel) get one ../ more, and a picture its version in images/<lang>/
    (tools/guide_art.py draws the watch in each language)."""
    if re.match(r'^([a-z]+:|#|//)', url):
        return url
    m = re.match(r'([^?#]*)(.*)', url)
    path, sep, rest = m.group(1), '', m.group(2)
    target = os.path.normpath(os.path.join(os.path.dirname(page), path)).replace(os.sep, '/')
    if target in PAGES:
        return url
    if target.startswith('images/') and os.path.exists(os.path.join(ROOT, 'images', lang, target[7:])):
        path = path.replace('images/', 'images/%s/' % lang, 1)
    if target.startswith('panel/'):
        rest = rest.replace('lang=en', 'lang=' + lang)
    return '../' + path + sep + rest


def translate(src, page, lang, table, missing):
    out = src
    for start, end, key in reversed(segments(src)):
        value = table.get(key)
        if value is None:
            missing.add(key)
            continue
        out = out[:start] + value + out[end:]
    out = out.replace('<html lang="en">', '<html lang="%s">' % lang, 1)
    out = re.sub(r'(<input type="hidden" name="language" value=")en(")', r'\g<1>%s\2' % lang, out)
    out = out.replace('<altcha-widget ', "<altcha-widget strings='%s' " % json.dumps(ALTCHA[lang], ensure_ascii=False), 1)
    out = re.sub(r'<!-- suggest -->.*?<!-- /suggest -->\n?', '', out, flags=re.S)
    out = re.sub(r'(\s(?:href|src)=")([^"]*)(")', lambda m: m.group(1) + fix_url(m.group(2), page, lang) + m.group(3), out)
    return with_menus(out, page, lang)


def tags(html):
    """The tags of a segment, to check a translation keeps them (links, bold, …)."""
    return sorted(re.findall(r'<[^>]+>', html))


def check(write=False):
    keys = wanted_keys()
    ok = True
    for lang in LANGS:
        if lang == 'en':
            continue
        table = load(lang)
        missing = [k for k in keys if table.get(k) is None]
        unused = [k for k in table if k not in keys]
        broken = [k for k in keys if table.get(k) is not None and tags(k) != tags(table[k])]
        print('%s: %d segments, %d missing, %d unused, %d with other tags' % (lang, len(keys), len(missing), len(unused), len(broken)))
        for k in broken:
            print('  tags differ: ' + k[:100])
        if missing or broken:
            ok = False
        if write:
            save(lang, {k: table.get(k) for k in keys})
    return ok


def with_css_version(src):
    """The stylesheet link carries a hash of the file, so after a change no browser mixes the new
    page with the old stylesheet from its cache."""
    with open(os.path.join(ROOT, 'css', 'site.css'), 'rb') as f:
        version = hashlib.sha256(f.read()).hexdigest()[:8]
    return re.sub(r'(css/site\.css)(\?v=\w+)?"', r'\1?v=%s"' % version, src)


def build():
    sources = english()
    for page, src in sources.items():
        new = with_css_version(with_menus(src, page, 'en'))
        if new != src:
            open(os.path.join(ROOT, page), 'w', encoding='utf-8').write(new)
            sources[page] = new
    problems = []
    for lang in LANGS:
        if lang == 'en':
            continue
        table = load(lang)
        missing = set()
        for page, src in sources.items():
            out = translate(src, page, lang, table, missing)
            path = os.path.join(ROOT, lang, page)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'w', encoding='utf-8').write(out)
        if missing:
            problems.append('%s: %d missing, e.g. %s' % (lang, len(missing), sorted(missing)[0][:80]))
    if problems:
        raise SystemExit('Translations missing (run extract and fill i18n/*.json):\n' + '\n'.join(problems))
    print('built ' + ', '.join(l for l in LANGS if l != 'en'))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if cmd == 'build':
        build()
    elif cmd == 'extract':
        check(write=True)
    else:
        sys.exit(0 if check() else 1)
