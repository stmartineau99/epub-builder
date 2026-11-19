// Playwright from readest's node_modules (readest/ sits next to tools/, see ~/Documents/Chinese/CONTEXT.md)
const { chromium, webkit } = await import(new URL('../../../readest/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright/index.mjs', import.meta.url))
const [,, engine] = process.argv
const browser = engine === 'webkit' ? await webkit.launch() : await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage({ viewport: { width: 390, height: 760 } })
await page.goto('http://localhost:8765/foliate-js/reader.html?url=/book.epub')
await page.waitForFunction(() => globalThis.reader?.view?.book, null, { timeout: 20000 }); await page.waitForTimeout(2500)
const fix = process.argv[3]
for (let k = 0; k < 4; k++) { await page.evaluate(() => reader.view.next()); await page.waitForTimeout(700) }
if (fix) {
  await page.evaluate(css => { for (const c of reader.view.renderer.getContents()) { const st = c.doc.createElement('style'); st.textContent = css; c.doc.head.append(st) } }, fix)
  await page.evaluate(() => reader.view.renderer.render?.())
  await page.waitForTimeout(1200)
}
await page.screenshot({ path: process.argv[4] })
const info = await page.evaluate(() => {
  const docs = reader.view.renderer.getContents().map(c => c.doc)
  for (const doc of docs) {
    const pic = doc.querySelector('div.picture'); if (!pic) continue
    const fr = pic.querySelector('.frame'), img = pic.querySelector('img'), cs = doc.defaultView.getComputedStyle(fr), ics = doc.defaultView.getComputedStyle(img)
    const r = e => { const b = e.getBoundingClientRect(); return [b.left|0, b.top|0, b.width|0, b.height|0] }
    const root = doc.defaultView.getComputedStyle(doc.documentElement)
    return { html: [doc.documentElement.clientWidth, doc.documentElement.clientHeight, doc.defaultView.innerWidth, doc.defaultView.innerHeight],
      availW: root.getPropertyValue('--available-width'), availH: root.getPropertyValue('--available-height'),
      columnWidth: root.columnWidth, wrapper: r(pic), frame: r(fr), frameFloat: cs.float, frameW: cs.width, frameH: cs.height,
      frameMinW: cs.minWidth, frameMaxW: cs.maxWidth, img: r(img), imgMaxH: ics.maxHeight, imgMaxW: ics.maxWidth, inlineImg: img.getAttribute('style') }
  }
})
console.log(JSON.stringify(info, null, 1))
await browser.close()
