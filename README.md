# Padel Punto website

The public website of Padel Punto, served by GitHub Pages at **padelpunto.github.io**.

| Path | What it is |
| --- | --- |
| `index.html` | the start page |
| `help/` | the guides: first steps, options explained (`scoring.html`), set up Panel, questions |
| `css/site.css` | the styles shared by all pages |
| `images/` | logo and screenshots of the watch app and Panel (`images/guide/` for the guides; `images/de/` … the watch in that language) |
| `de/`, `es/`, `fr/`, `it/` | the translated pages, **built** by `tools/i18n.py`: don't edit them |
| `i18n/` | the translations, one file per language: English text → translated text |
| `fonts/` | Barlow Condensed (OFL) and Ubuntu (Ubuntu Font Licence), as WOFF2 (converted losslessly from the original TTF), with their licences |
| `tools/` | `guide_art.py [lang]` draws the watch pictures of the guides from the simulated watch of the watch-zepp repo (needs it next to this one as `../Uhr`, or `PP_WATCH=<path>`); `share_art.py` draws `images/share.jpg`, the picture shown for a shared link; `i18n.py` builds the languages; `panel_link.py` points the download button at the newest Panel release (run it after every Panel release); `check.py` checks links, translations and the download button, also on GitHub after every push |
| `panel/` | a copy of the Panel designs from `app-android` (`app/src/main/assets/designs`), without `previews/`, shown as a live demo with `?demo&lang=en`. The files keep their first names: `band` Stadium, `board` Classic, `duel` Versus, `arena` Studio, `court` Pista |

Open `index.html` in a browser to look at it. The LED dots of the live demo only get their size
with a server: `python3 -m http.server -b 127.0.0.1`.

## Languages

English is the source, at the root. German, Spanish, French and Italian (the languages of the
watch app) are built from it: every page has a language menu, and a first visit from outside
with a browser in one of these languages goes to that version (no cookies, no storage).

After changing an English page:

```sh
python3 tools/i18n.py extract   # new or changed texts appear in i18n/*.json with the value null
# translate them, then
python3 tools/i18n.py build     # writes de/ es/ fr/ it/ and the language menu; stops if a text is missing
```

The watch pictures per language: `PP_WATCH=<watch repo at the store version> python3 tools/guide_art.py de`
(and `es`, `fr`, `it`). The tablet pictures come from `docs/images/tablet` of `app-android` and stay English.

## License

[GPL-3.0](LICENSE), like the apps. The fonts keep their own licences: Barlow Condensed under the
[SIL Open Font License](fonts/OFL-BarlowCondensed.txt), Ubuntu under the [Ubuntu Font Licence](fonts/UFL.txt).
