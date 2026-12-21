// Druckt eine HTML-Fassung des Aufgabenbuchs als PDF (A4), mit demselben Chromium wie die Proben.
//   node scripts/aufgabenbuch_pdf.js eidl/aufgabenbuch/aufgabenbuch_review.html eidl/aufgabenbuch/aufgabenbuch_review.pdf
// playwright ist keine Abhaengigkeit dieses Repos: NODE_PATH wie bei eidl/e2e/*.js.
// Aufgerufen von scripts/aufgabenbuch.py --pdf.
const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const [ein, aus] = process.argv.slice(2);
  if (!ein || !aus) {
    console.error("Aufruf: node scripts/aufgabenbuch_pdf.js EIN.html AUS.pdf");
    process.exit(2);
  }
  const browser = await chromium.launch();
  const page = await browser.newPage();
  // Die Seite laedt nichts von aussen: alles steht inline. Wer es doch versucht, faellt auf.
  page.on("request", (r) => {
    if (!r.url().startsWith("file:")) console.error(`fremde Anfrage: ${r.url()}`);
  });
  await page.goto("file://" + path.resolve(ein), { waitUntil: "load" });
  await page.pdf({
    path: aus, format: "A4", printBackground: true,
    margin: { top: "18mm", bottom: "18mm", left: "16mm", right: "16mm" },
    displayHeaderFooter: true,
    headerTemplate: "<span></span>",
    footerTemplate: '<div style="font:8px system-ui;width:100%;text-align:center;color:#777">' +
      '<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
  });
  await browser.close();
})();
