// Playwright from readest's node_modules (readest/ sits next to tools/, see ~/Documents/Chinese/CONTEXT.md)
const { chromium, webkit } = await import(new URL('../../../readest/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright/index.mjs', import.meta.url))
const [,, engine, file, flow, out] = process.argv
const browser = engine === 'webkit' ? await webkit.launch() : await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage({ viewport: { width: 390, height: 760 }, deviceScaleFactor: 2 })
page.on('pageerror', e => console.log('pageerror', e.message))
await page.goto('http://localhost:8765/foliate-js/reader.html?url=/book.epub')
await page.waitForFunction(() => globalThis.reader?.view?.book, null, { timeout: 20000 })
const index = await page.evaluate(f => reader.view.book.sections.findIndex(s => s.id?.includes(f) || s.href?.includes?.(f)), file)
console.log('section', index)
await page.evaluate(flow => reader.view.renderer.setAttribute('flow', flow), flow)
await page.evaluate(i => reader.view.goTo(i), index)
await page.waitForTimeout(2000)
for (let k = 0; k < 7; k++) {
  await page.screenshot({ path: out.replace('.png', `_${k}.png`) })
  await page.evaluate(() => reader.view.next())
  await page.waitForTimeout(900)
}
await browser.close()
