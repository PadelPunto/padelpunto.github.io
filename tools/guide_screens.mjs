// Records the watch screens for the help guides on the simulated watch of the watch-zepp repo
// (test/mock/watch.mjs): special moments of a match (Golden Point, Star Point, tiebreak, set won,
// match won, end confirmation), history, court time and the whole options page.
// Output: { name: { widgets, h } } as JSON on stdout; h is the height of a scrolled page.
// Usage (from the watch-zepp folder): node --import ./test/mock/setup.mjs <website>/tools/guide_screens.mjs [en|de|es|fr|it]
// tools/guide_art.py runs this itself. PP_WATCH: another copy of the watch repo (default ../Uhr).
const WATCH = process.env.PP_WATCH || new URL('../../Uhr', import.meta.url).pathname
const { Watch } = await import(WATCH + '/test/mock/watch.mjs')
const { STRINGS } = await import(WATCH + '/locales/index.js')

const LANG = process.argv[2] || 'en'
const T = STRINGS[LANG]
const LANGUAGE = { en: 2, es: 3, fr: 6, de: 7, it: 10 }[LANG] // Zepp OS language codes
const screens = {}
const snap = (w) => JSON.parse(JSON.stringify(w.visible().map(({ type, props }) => ({ type, props }))))

// A fresh watch in the language with these options, in a new match that the own team serves.
function match(cfg = {}) {
  const w = new Watch()
  w.zos.language = LANGUAGE
  w.files.set('cfg.json', JSON.stringify(cfg))
  w.launch()
  w.press(T.newGame)
  w.tapAt(195, 300) // own team (bottom card) serves
  w.tick(1500)
  w.heartRate(138)
  return w
}
const tap = (w, t, n) => {
  for (let i = 0; i < n; i++) {
    if (w.page.inst.bannerOn) w.tapAt(195, 222).tick(400)
    w.tapAt(60, [238, 54][t] + 90).tick(200)
  }
}
const games = (w, t, n) => tap(w, t, 4 * n)
const settle = (w) => w.tick(6000) // the change-ends badge goes away
const later = (w, min) => w.tick(min * 60000) // match time on the top line
const keep = (name, w) => (screens[name] = { widgets: snap(w) })

// Golden Point: 40:40, both lime bars (the receivers choose the side).
let w = match({ mode: 'golden' })
later(w, 12), tap(w, 0, 3), tap(w, 1, 3), settle(w)
keep('golden', w), w.done()

// Star Point: the second deuce of three.
w = match({ mode: 'star' })
tap(w, 0, 3), tap(w, 1, 3), tap(w, 0, 1), tap(w, 1, 1), later(w, 21), settle(w)
keep('star', w), w.done()

// Advantage: AD for the own team.
w = match()
tap(w, 0, 3), tap(w, 1, 3), tap(w, 0, 1), later(w, 9), settle(w)
keep('advantage', w), w.done()

// Tiebreak in short sets: 4:4, then 3:2 in points.
w = match({ games: 4 })
for (let i = 0; i < 4; i++) games(w, 0, 1), games(w, 1, 1)
tap(w, 0, 3), tap(w, 1, 2), later(w, 41), settle(w)
keep('tiebreak', w), w.done()

// The banner after a set won 6:4.
w = match()
later(w, 37), games(w, 0, 3), games(w, 1, 4), games(w, 0, 3)
keep('set', w)
// ... and the end confirmation in the second set.
w.tapAt(195, 222).tick(400)
tap(w, 0, 2), settle(w)
w.tapAt(245, 419).tick(100)
keep('confirm', w), w.done()

// A match won (1 set of 4 games), then the history and the court time.
w = match({ bestOf: 1, games: 4 })
later(w, 33), games(w, 0, 2), games(w, 1, 1), games(w, 0, 2), settle(w)
keep('win', w)
w.tapAt(245, 419).tick(100).tapAt(245, 419).tick(400) // end, confirm
w.tapAt(236, 372).tick(200) // history, third of the round buttons
keep('history', w)
w.key('back').tick(200)
w.tapAt(154, 372).tick(200) // court time, second of the round buttons
keep('court-time', w), w.done()

// The whole options page (it scrolls): every widget at its page position.
w = new Watch()
w.zos.language = LANGUAGE
w.launch()
w.tapAt(318, 372)
const all = snap(w)
screens.options = { widgets: all, h: Math.max(...all.map((x) => (x.props.y || 0) + (x.props.h || 0))) + 40 }
// The group headings as the watch shows them, for cutting the page into parts.
screens.options.heads = Object.fromEntries(['secTeams', 'secMatch', 'secGeneral'].map((k) => [k, T[k].toUpperCase()]))
w.done()

// Pairing with Panel, matching the tablet pictures (code PPP-7394, check number 27): the
// explanation, the check number, the paired tablet, and the start screen with the lime Panel button.
w = new Watch()
w.zos.language = LANGUAGE
Math.random = () => 0.19 // check number 10 + floor(0.19 * 90) = 27
w.launch()
w.tapAt(342, 119) // the round Panel button right of the logo
keep('pair-how', w)
w.press(T.panelPair)
w.zos.ble.advertise('PPP-7394+')
for (let t = 0; t < 600; t += 50) w.tick(50)
keep('pair-check', w)
w.zos.ble.advertise('PPP-7394=27')
w.flush()
w.tick(3000) // the "Paired" toast goes away
keep('pair-done', w)
w.press(T.back)
keep('pair-start', w)
w.done()

process.stdout.write(JSON.stringify(screens))
