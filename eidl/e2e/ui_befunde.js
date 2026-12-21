// Prueft Befund 7 aus dem Usability-Durchgang 001 gegen den gebauten Baum: Erfolgsmeldung, Editorinhalt,
// Beschriftung der Seitenknoepfe und Erreichbarkeit der Hinweise eines bestandenen Schritts.
// Dazu seit dem 16.11.2026 die Fehlergrenze: wenn eine Komponente wirft, muss die Fehlerseite
// kommen und nicht eine weisse. Das haengt an `ErrorBoundary` aus `Feedback.js`, und die kommt
// ohne REACT_APP_SENTRY_DSN aus `src/sentry_aus.jsx` statt aus @sentry/react
// (Abhängigkeitsabbau, Stufe C) -- also wird sie hier gemessen und nicht geglaubt.
//   node eidl/e2e/ui_befunde.js [BASE_URL] [SCREENSHOT_DIR]
// playwright wie in e2e_browser.js ueber NODE_PATH.
const { chromium } = require("playwright");
const BASE = process.argv[2] || "http://127.0.0.1:8765";
let ok = true;
const sagt = (gut, text) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${text}`); };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  // Der Lauscher stand bis zum 16.11.2026 erst am Ende der Probe -- er konnte damit nur die
  // letzten Millisekunden sehen, und „keine Konsolenfehler" war fast keine Zusage. Jetzt deckt
  // er den ganzen Lauf ab.
  const konsole = [];
  page.on("console", (m) => m.type() === "error" && konsole.push(m.text()));
  await page.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`);
  await page.waitForSelector("#editor", { timeout: 60000 });

  const zurueck = page.locator(".previous-button");
  const zurueckText = (await zurueck.count()) ? await zurueck.first().innerText() : "";
  sagt((await zurueck.count()) === 0 || /page|Seite/i.test(zurueckText),
       `der Zurück-Knopf nennt die Seite: „${zurueckText.trim() || "(nicht vorhanden)"}“`);

  const code = "def hadamard(v, w):\n    return v * w\nresult = hadamard(v, w)";
  await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
  await page.locator('[data-role="run"]').click();
  await page.getByText("Über welche Achse wird summiert?").first().waitFor({ timeout: 180000 });
  await page.waitForTimeout(600);

  sagt((await page.locator(".step-passed-badge").count()) === 1,
       `genau ein Haken nach einem bestandenen Schritt (gefunden: ${await page.locator(".step-passed-badge").count()})`);
  const badge = await page.locator(".step-passed-badge").first().innerText().catch(() => "");
  // Beide ausgelieferten Sprachen, damit die Probe nicht an der Uebersetzung scheitert.
  sagt(/Passed|Geschafft/.test(badge), `der Haken sagt etwas: „${badge.trim()}“`);

  const editor = await page.evaluate(() => document.querySelector("#editor").env.editor.getValue());
  // Bis zum 27.11.2026 war der Editor danach leer. Seit Kapitel 0 im Format „Frage, Geruest,
  // Aufloesung“ steht dort das Geruest des naechsten Schritts (`moveStep` in book/store.js).
  sagt(/def scalprod/.test(editor) && /\.\.\./.test(editor),
       `danach steht das Geruest von 0.2 im Editor (${JSON.stringify(editor.split("\n")[0])})`);

  const details = page.locator(".step-passed-hints");
  sagt((await details.count()) === 1, "der bestandene Schritt hat einen Hinweis-Aufklapper");
  await details.locator("summary").first().click();
  const hinweise = await details.locator(".hint-body").count();
  sagt(hinweise >= 2, `aufgeklappt stehen ${hinweise} Hinweise da`);
  const text = await details.first().innerText();
  sagt(text.length > 80, `sie haben Inhalt (${text.length} Zeichen)`);

  // zweiter Schritt: der Haken darf sich nicht vervielfachen oder verschwinden
  await page.evaluate(() => document.querySelector("#editor").env.editor
    .setValue("result = (v * w).sum(dim=0)", 1));
  await page.locator('[data-role="run"]').click();
  await page.getByText("Stehen zwei Vektoren senkrecht?").first().waitFor({ timeout: 180000 });
  await page.waitForTimeout(600);
  sagt((await page.locator(".step-passed-badge").count()) === 2,
       `nach dem zweiten Schritt zwei Haken (gefunden: ${await page.locator(".step-passed-badge").count()})`);

  sagt(konsole.length === 0,
       `keine Konsolenfehler${konsole.length ? `: ${konsole[0].slice(0, 120)}` : ""}`);
  await page.screenshot({ path: process.argv[3] ? `${process.argv[3]}/ui_befunde.png` : "/tmp/ui.png" });

  // ---------- die Fehlergrenze, absichtlich ausgeloest ----------
  // `pages` auf null zu setzen laesst `currentStep` (book/store.js:129) werfen: ein echter Fehler
  // beim Rendern, wie ihn ein Fehler im Programm auch ausloesen wuerde. Steht danach nur eine
  // weisse Seite da, hat die Grenze nicht gefangen. Dieser Block kommt zuletzt, weil er den
  // Zustand der Seite kaputt macht.
  const fehlerseite = () => page.getByText(/schiefgegangen|went wrong/i).count();
  sagt((await fehlerseite()) === 0, "vorher steht keine Fehlerseite da (sonst misst der Rest nichts)");
  const vorher = konsole.length;
  await page.evaluate(() => window.reduxStore.dispatch(
    {type: "book_SET_STATE", path: "pages", value: null}));
  await page.waitForTimeout(1500);

  sagt((await fehlerseite()) > 0, "ein Fehler beim Rendern bringt die Fehlerseite, nicht eine weisse");
  const inhalt = await page.evaluate(() => document.body.innerText);
  sagt(/TypeError|Error/.test(inhalt),
       `der Fehler selbst steht lesbar da: „${(inhalt.split("\n").find((z) => /Error/.test(z)) || "").trim().slice(0, 80)}“`);
  sagt(konsole.length > vorher,
       `und er ist wirklich geworfen worden (${konsole.length - vorher} Konsolenfehler mehr)`);
  sagt((await page.locator(".navbar").count()) === 1,
       "die Navigation steht noch -- die innere Grenze hat gefangen, nicht die aeussere");
  sagt(!/gemeldet|been reported/i.test(inhalt),
       "und die Seite verspricht nicht, den Fehler gemeldet zu haben (es gibt kein Sentry)");

  await page.screenshot({ path: process.argv[3] ? `${process.argv[3]}/ui_fehlergrenze.png` : "/tmp/ui_fehlergrenze.png" });
  await browser.close();
  process.exit(ok ? 0 : 1);
})();
