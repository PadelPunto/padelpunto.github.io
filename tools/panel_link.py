# Points the download button of the website (in the guide "Set up Panel") at a released version of Panel. The file name carries
# the version (PadelPuntoPanel-1.1.2.apk), so this has to run after every Panel release.
#
# Usage:
#   python3 tools/panel_link.py           the newest release on GitHub
#   python3 tools/panel_link.py 1.1.2     this version
#   python3 tools/panel_link.py check     change nothing, exit 1 if the website is behind
# It stops if the file can't be downloaded, and builds the languages afterwards.
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PAGES = ['help/panel.html']  # the start page leads to this guide
REPO = 'PadelPunto/app-android'
LINK = re.compile(r'https://github\.com/PadelPunto/app-android/releases/download/v([\d.]+)/PadelPuntoPanel-([\d.]+)\.apk')


def newest():
    with urllib.request.urlopen('https://api.github.com/repos/%s/releases/latest' % REPO, timeout=20) as r:
        return json.load(r)['tag_name'].lstrip('v')


def read(page):
    with open(os.path.join(ROOT, page), encoding='utf-8') as f:
        return f.read()


arg = sys.argv[1] if len(sys.argv) > 1 else ''
version = arg if re.fullmatch(r'\d+\.\d+\.\d+', arg) else newest()
if arg not in ('', 'check', version):
    raise SystemExit('Not a version: ' + arg)
url = 'https://github.com/%s/releases/download/v%s/PadelPuntoPanel-%s.apk' % (REPO, version, version)

found = {page: [m.group(0) for m in LINK.finditer(read(page))] for page in PAGES}
for page, links in found.items():
    if not links:
        raise SystemExit('No download link found in ' + page)
if arg == 'check':
    old = [page for page, links in found.items() if set(links) != {url}]
    print('newest Panel: %s, website: %s' % (version, 'behind in ' + ', '.join(old) if old else 'up to date'))
    sys.exit(1 if old else 0)

try:
    urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=20).close()
except urllib.error.HTTPError as e:
    raise SystemExit('Not on GitHub (%s): %s' % (e.code, url))
for page in PAGES:
    src = read(page)
    with open(os.path.join(ROOT, page), 'w', encoding='utf-8') as f:
        f.write(LINK.sub(url, src))
print('download link: Panel ' + version, flush=True)
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'i18n.py'), 'build'], check=True)
