# reader_test

Render a built epub in foliate-js's own `reader.html` (the paginator readest uses) with Playwright, in Chrome
(Android's WebView engine) and WebKit (iOS), to see and measure layout bugs without the phone.

```
D=~/Documents/Chinese/tools/epub-builder/reader_test
mkdir -p /tmp/fserve && ln -sfn ~/Documents/Chinese/readest/packages/foliate-js /tmp/fserve/foliate-js
cp ~/Documents/Chinese/books/小王子.epub /tmp/fserve/book.epub
python3 -m http.server 8765 --directory /tmp/fserve &
cd ~/Documents/Chinese/readest   # for its node_modules (Playwright 1.60)
micromamba run -n readest node $D/shoot.mjs chromium ch006 paginated /tmp/shot.png   # 7 pages → /tmp/shot_0.png …
micromamba run -n readest node $D/measure.mjs chromium "" /tmp/m.png   # boxes of the first picture, as JSON
```

- `shoot.mjs ENGINE SECTION FLOW OUT`: screenshots 7 consecutive pages. `reader.view.goTo(index)` doesn't jump
  in the standalone reader yet, so it starts at the book's beginning (chapter 1 is reached by page 4).
- `measure.mjs ENGINE CSS OUT`: pages 4 times, optionally injects CSS, prints the wrapper/frame/img boxes and
  readest's `--available-*` values, saves a screenshot.
- Readest's own injected CSS (`apps/readest-app/src/utils/style.ts`) is not loaded here; the phone is the final
  check.
