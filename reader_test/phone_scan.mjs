// foliate-js reader set up like readest on an iPhone: one column, readest's margins, readest's injected CSS.
const { webkit } = await import('/Users/s.martineau/Chinese/readest/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright/index.mjs')
const DIR = new URL('./', import.meta.url).pathname  // readest.css here
// env: PORT (default 8765), SHOTS = folder for the screenshots (default: no screenshots)
const PORT = process.env.PORT || '8765', SHOTS = process.env.SHOTS ? process.env.SHOTS.replace(/\/?$/, '/') : ''
if (SHOTS) (await import('node:fs')).mkdirSync(SHOTS, { recursive: true })
// env FONT: readest's font size in px (default 16, readest's default)
const css = (await import('node:fs')).readFileSync(DIR + 'readest.css', 'utf8').replace(/(--font-size: |font-size: )16px( !important;|;\n\s*--min)/g, (m, a, b) => a + (process.env.FONT || 16) + 'px' + b)
const [flow = 'paginated', maxPages = '400'] = process.argv.slice(2)
const b = await webkit.launch(); const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 })
await p.goto(`http://127.0.0.1:${PORT}/foliate-js/reader.html?url=/book.epub`)
await p.waitForFunction(() => globalThis.reader?.view?.renderer, null, { timeout: 30000 }); await p.waitForTimeout(2000)
await p.evaluate(flow => { const r = reader.view.renderer
  for (const [k, v] of Object.entries({ flow, 'max-column-count': '1', 'max-inline-size': '1440px', 'max-block-size': '2560px', gap: '5%', 'margin-top': '44px', 'margin-bottom': '44px', 'margin-left': '16px', 'margin-right': '16px' })) r.setAttribute(k, v) }, flow)
await p.waitForTimeout(1500)
const seen = new Map(); 
for (let k = 0; k < +maxPages && seen.size < 46; k++) {
  const res = await p.evaluate(({ css, flow }) => { const out = []
    for (const c of reader.view.renderer.getContents()) { const d = c.doc
      if (!d.getElementById('rd')) { const s = d.createElement('style'); s.id = 'rd'; s.textContent = css; d.head.append(s); d.body.classList.add(flow === 'scrolled' ? 'scroll-mode' : 'paginated-mode') }
      let i = 0
      for (const img of d.querySelectorAll('div.picture img')) {
        const ib = img.getBoundingClientRect(), fb = img.parentElement.getBoundingClientRect(), rg = d.createRange(); let hits = 0
        for (const para of d.querySelectorAll('p')) { rg.selectNodeContents(para); for (const t of rg.getClientRects()) { const w = Math.min(t.right, ib.right) - Math.max(t.left, ib.left), h = Math.min(t.bottom, ib.bottom) - Math.max(t.top, ib.top); if (w > 2 && h > 2) hits++ } }
        const cs = d.defaultView.getComputedStyle(d.documentElement)
        // img position in the top-level page: the iframe's position plus the img's position in the iframe
        const fr = d.defaultView.frameElement.getBoundingClientRect(), L = fr.left + ib.left, T = fr.top + ib.top
        const vw = Math.max(0, Math.min(L + ib.width, innerWidth) - Math.max(L, 0)), vh = Math.max(0, Math.min(T + ib.height, innerHeight) - Math.max(T, 0))
        const vis = ib.width * ib.height ? vw * vh / (ib.width * ib.height) : 0
        out.push({ vis, name: String(c.index).padStart(3, '0') + '.' + (i++), cls: img.closest('div.picture').className.replace('picture ', ''), hits, img: [ib.width | 0, ib.height | 0], frame: [fb.width | 0, fb.height | 0], page: [cs.getPropertyValue('--available-width'), cs.getPropertyValue('--available-height')].join('x') })
      } }
    return out }, { css, flow })
  // keep the measurement from the page where the picture is on the screen (pages not yet shown can be unfinished)
  for (const x of res) if (!seen.has(x.name) || (x.vis > 0.5 && !seen.get(x.name).shot)) seen.set(x.name, x)
  // one screenshot per picture, on the first page where at least half of it is on the screen
  const fresh = res.filter(x => x.vis > 0.5 && !seen.get(x.name).shot)
  if (SHOTS && fresh.length) { fresh.forEach(x => seen.get(x.name).shot = 1); await p.screenshot({ path: `${SHOTS}${flow}_${fresh.map(x => x.name).join('_')}.png` }) }
  await p.evaluate(() => reader.view.next()); await p.waitForTimeout(300)
}
let n = 0
for (const x of [...seen.values()].sort((a, b) => a.name.localeCompare(b.name))) console.log(`pic${++n}`, x.name, x.cls, 'img', x.img.join('x'), 'frame', x.frame.join('x'), 'page', x.page, 'text over picture', x.hits, x.shot ? '' : 'NO SHOT')
await b.close()
