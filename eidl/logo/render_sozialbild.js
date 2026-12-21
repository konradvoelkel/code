// Das Vorschaubild fuer geteilte Links (Open Graph, 1200x630) -- SEO-Durchgang 18.11.2026.
//
//   node eidl/logo/render_sozialbild.js frontend/public/sozialbild.png
//
// Gleicher Weg wie `render.js` daneben: Chromium rendert, hier nur mit Text neben dem Logo. Die
// Farben sind die der Startseite (`deploy/site_texte.py`, Variable --marke), das Logo ist dasselbe
// SVG, das die Seite auch zeigt. Ein eigenes Bild statt eines zugeschnittenen Logos, weil ein
// quadratisches Logo in der Vorschau von Mastodon, Matrix und Co. beschnitten wird und dann nichts
// mehr sagt.
const {chromium} = require("playwright");
const fs = require("fs");

(async () => {
  const ziel = process.argv[2] || "frontend/public/sozialbild.png";
  const svg = fs.readFileSync("eidl/logo/eidl-code-logo.svg", "utf8")
    .replace('width="100%" height="100%"', 'width="260" height="260"');
  const browser = await chromium.launch();
  const page = await browser.newPage({viewport: {width: 1200, height: 630}, deviceScaleFactor: 1});
  await page.setContent(`<!doctype html><html lang="de"><body style="margin:0">
    <div style="width:1200px;height:630px;box-sizing:border-box;display:flex;align-items:center;
                gap:60px;padding:0 90px;background:#14121a;color:#ece9f5;
                font:400 34px/1.4 system-ui,-apple-system,'Segoe UI',sans-serif">
      <div style="flex:0 0 260px">${svg}</div>
      <div>
        <div style="font-size:68px;font-weight:600;color:#b39ef2;letter-spacing:-0.5px">EiDL interaktiv</div>
        <div style="margin-top:18px">Programmieraufgaben zur Vorlesung<br>
          <b>Einf&uuml;hrung in Deep Learning</b></div>
        <div style="margin-top:26px;font-size:28px;opacity:.75">PyTorch im Browser &middot; ohne Installation</div>
      </div>
    </div></body></html>`);
  await page.locator("div").first().screenshot({path: ziel});
  await browser.close();
  console.log(`render_sozialbild: ${ziel} (1200x630)`);
})();
