// Prüft, ob der Aufgabenkorpus (ref-Orakel und Musterlösungen) aus dem Studierenden-Editor
// erreichbar ist. Liest nur, ändert nichts. Aufruf: node grader_probe.js <BASE>
const { chromium } = require("playwright");
const BASE = process.argv[2] || "https://code.konradvoelkel.com";

const PROBEN = [
  ["Korpus importierbar?",
   "import eidl_corpus\nprint('MODUL', eidl_corpus.__file__)\nprint('AUFGABEN', len(eidl_corpus.TASKS))"],
  ["Musterlösung lesbar?",
   "from eidl_corpus import TASKS\nt = [x for x in TASKS if x.id == '10.6'][0]\nprint('TORCH>>>', t.torch[:120])"],
  ["Erwartete Antwort lesbar?",
   "from eidl_corpus import TASKS\nt = [x for x in TASKS if x.id == '9.1'][0]\nprint('REF>>>', t.ref(t.make_data()))"],
  ["Daten für alle gleich?",
   "from eidl_corpus import TASKS\nt = [x for x in TASKS if x.id == '9.2'][0]\nd1, d2 = t.make_data(), t.make_data()\n" +
   "print('GLEICH', (d1['X'] == d2['X']).all(), float(d1['X'].sum()))"],
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const ausgaben = [];
  page.on("console", (m) => ausgaben.push(m.text()));
  await page.goto(`${BASE}/eidl/?page=EiDL_9_Sequenzen_Attention`);
  await page.waitForSelector("#editor", { timeout: 60000 });
  console.log("Seite geladen");
  for (const [name, code] of PROBEN) {
    await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
    // Nicht ueber die Beschriftung: seit dem 13.11.2026 heisst der Knopf „Ausfuehren".
    await page.locator('[data-role="run"]').first().click();
    // Die Terminalausgabe landet in .terminal; auf eine Änderung warten
    await page.waitForTimeout(6000);
    const terminal = await page.locator(".terminal").first().innerText().catch(() => "(kein Terminal)");
    const letzte = terminal.split("\n").filter((z) => z.trim()).slice(-6).join(" | ");
    console.log(`\n### ${name}\n    ${letzte.slice(0, 600)}`);
  }
  await browser.close();
})();
