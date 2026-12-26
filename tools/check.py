# Checks the website before it goes online; .github/workflows/test.yml runs it on every push.
#   - every link, picture, stylesheet and script inside the site exists, also the #part of a page
#   - no translation is missing or unused, and de/ es/ fr/ it/ are built from the English pages
#   - the download button leads to the newest Panel release                (needs the internet)
#   - links to other websites still work                                   (needs the internet)
#
# Usage:
#   python3 tools/check.py            everything
#   python3 tools/check.py offline    only what needs no internet
# Exit 1 if something is wrong. A website that does not answer is only a note: it may be busy or
# turn away scripts, and that is no mistake of ours. Only "not found" (404, 410) counts as broken.
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import unquote

sys.dont_write_bytecode = True  # no __pycache__ in the repository
import i18n  # noqa: E402

ROOT = i18n.ROOT
SITE = 'https://padelpunto.github.io/'
PAGES = [os.path.join('' if lang == 'en' else lang, page) for lang in i18n.LANGS for page in i18n.PAGES]


class Links(HTMLParser):
    def __init__(self, src):
        super().__init__()
        self.links, self.ids = [], set()
        self.feed(src)

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == 'id':
                self.ids.add(value)
            elif name in ('href', 'src', 'poster') and value:
                self.links.append(value)
            elif name == 'srcset' and value:
                self.links += [part.split()[0] for part in value.split(',')]
            elif name == 'content' and value and value.startswith(SITE):
                self.links.append(value)  # the picture and address for a shared link


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def local_links():
    """Problems inside the site, and the links that lead out of it: {url: page}."""
    pages = {page: Links(read(page)) for page in PAGES}
    problems, outside = [], {}
    for page, found in pages.items():
        for url in found.links:
            path = url
            if url.startswith(SITE):
                path = '/' + url[len(SITE):]
            elif re.match(r'[a-z][a-z0-9+.-]*:|//', url):
                if url.startswith('http'):
                    outside.setdefault(url.split('#')[0], page)
                continue
            path, _, part = path.partition('#')
            path = unquote(path.split('?')[0])
            target = os.path.normpath(path.lstrip('/') if path.startswith('/') else os.path.join(os.path.dirname(page), path)) if path else page
            if os.path.isdir(os.path.join(ROOT, target)):
                target = os.path.normpath(os.path.join(target, 'index.html'))
            if target.startswith('..') or not os.path.exists(os.path.join(ROOT, target)):
                problems.append('%s: %s does not exist' % (page, url))
            elif part and target in pages and unquote(part) not in pages[target].ids:
                problems.append('%s: %s, no such part on the page' % (page, url))
    for name in sorted(os.listdir(os.path.join(ROOT, 'css'))):
        for url in re.findall(r'url\(["\']?([^"\')]+)', read('css/' + name)):
            if not url.startswith(('data:', 'http', '#')) and not os.path.exists(os.path.join(ROOT, 'css', url.split('?')[0].split('#')[0])):
                problems.append('css/%s: %s does not exist' % (name, url))
    return problems, outside


def built():
    """The pages that differ from what tools/i18n.py builds (in a copy, nothing here changes)."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, 'site')
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        r = subprocess.run([sys.executable, os.path.join(copy, 'tools', 'i18n.py'), 'build'], capture_output=True, text=True)
        if r.returncode:
            return ['i18n.py build: ' + r.stderr.strip()]
        return ['%s is not what tools/i18n.py builds (run: python3 tools/i18n.py build)' % page
                for page in PAGES if open(os.path.join(copy, page), encoding='utf-8').read() != read(page)]


def answer(url):
    """The HTTP status, or a text if the website did not answer."""
    result = ''
    for _ in range(2):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (link check)'})
            with urllib.request.urlopen(request, timeout=15) as r:
                return r.status
        except urllib.error.HTTPError as e:
            result = e.code
        except (OSError, ValueError) as e:
            result = str(e)
    return result


def main():
    offline = sys.argv[1:] == ['offline']
    if sys.argv[1:] and not offline:
        raise SystemExit('Usage: python3 tools/check.py [offline]')
    problems, outside = local_links()
    print('%d pages, %d links to other websites' % (len(PAGES), len(outside)))
    if not i18n.check():
        problems.append('translations: missing or with other tags (list above)')
    keys = i18n.wanted_keys()
    problems += ['i18n/%s.json: unused: %s' % (lang, key[:80]) for lang in i18n.LANGS if lang != 'en' for key in i18n.load(lang) if key not in keys]
    problems += built()
    if not offline:
        sys.stdout.flush()
        if subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'panel_link.py'), 'check']).returncode:
            problems.append('the download button is behind (run: python3 tools/panel_link.py)')
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            for (url, page), status in zip(outside.items(), pool.map(answer, outside)):
                if status in (404, 410):
                    problems.append('%s: %s is gone (%s)' % (page, url, status))
                elif status != 200:
                    print('note: %s did not answer as expected (%s)' % (url, status))
    for p in problems:
        print('WRONG ' + p)
    print('%d problems' % len(problems) if problems else 'all fine')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
