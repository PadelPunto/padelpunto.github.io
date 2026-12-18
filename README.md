# Padel Punto website

The public website of Padel Punto, served by GitHub Pages at **padelpunto.github.io**.

| Path | What it is |
| --- | --- |
| `index.html` | the start page |
| `help/` | the guides: first steps, options explained (`scoring.html`), set up Panel, questions |
| `css/site.css` | the styles shared by all pages |
| `images/` | logo and screenshots of the watch app and Panel (`images/guide/` for the guides) |
| `fonts/` | Barlow Condensed (OFL) and Ubuntu (Ubuntu Font Licence), as WOFF2 (converted losslessly from the original TTF), with their licences |
| `tools/` | `guide_art.py` draws the extra watch pictures of the guides from the simulated watch of the watch-zepp repo (needs it next to this one as `../Uhr`) |
| `panel/` | a copy of the Panel designs from `app-android` (`app/src/main/assets/designs`), shown as a live demo with `?demo&lang=en` |

Open `index.html` in a browser to look at it; nothing needs to be built.

## License

[GPL-3.0](LICENSE), like the apps. The fonts keep their own licences: Barlow Condensed under the
[SIL Open Font License](fonts/OFL-BarlowCondensed.txt), Ubuntu under the [Ubuntu Font Licence](fonts/UFL.txt).
The Panel demo in `panel/` also uses Bebas Neue, under the [SIL Open Font License](panel/fonts/OFL-BebasNeue.txt).
