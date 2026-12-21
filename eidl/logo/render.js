// SVG -> PNG mit Chromium: node render.js in.svg out.png size
const { chromium } = require("playwright"); const fs = require("fs");
(async () => {
  const [, , inp, out, size] = process.argv; const s = +size;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: s, height: s }, deviceScaleFactor: 1 });
  await p.setContent(`<html><body style="margin:0;background:transparent">${fs.readFileSync(inp, "utf8").replace('width="100%" height="100%"', `width="${s}" height="${s}"`)}</body></html>`);
  await p.locator("svg").screenshot({ path: out, omitBackground: true }); await b.close();
})();
