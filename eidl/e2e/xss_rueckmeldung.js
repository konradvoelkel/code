// Befund 2 des Audits (13.11.2026) im Browser: kann eine Grader-Rueckmeldung den Tab entfuehren?
// Der Code im Editor definiert eine Funktion, die mit einem <meta http-equiv=refresh> im Fehlertext
// abbricht. Die CSP faengt <script> und onerror= ab, refresh NICHT -- escaped werden muss es in
// Python (eidl_corpus.fehlertext).
//   node eidl/e2e/xss_rueckmeldung.js [BASE_URL]
//
// Gemessen wird an Aufgabe 5.1: ihre Pruefung ruft `relu` ueber `ruft()` auf, und genau dort sitzt
// `fehlertext()`. Sie ist der erste Schritt ihrer Seite, man kommt also ohne Vorarbeit hin.
//
// Zwei Dinge, die diese Probe bis zum 14.11.2026 falsch gemacht hat und die man leicht wieder falsch
// macht:
//   * Sie lief gegen Aufgabe 0.1. Deren Grader vergleicht nur `result` und ruft die Funktion der
//     Studierenden nie auf -- der Fehler feuerte also nie, und die gesuchte Meldung konnte gar nicht
//     entstehen.
//   * Sie suchte den Text in `body.innerText`. Darin steht aber der Editor mit dem *eigenen*
//     Eingabecode: die Probe bestand an ihrer eigenen Eingabe. Gelesen wird deshalb nur noch die
//     Meldung des Graders, und zwar ihr HTML.
// `document.querySelector(".ace_editor")` ist aus demselben Grund gegen `#editor` getauscht: der
// erste Ace im DOM muss nicht der Editor sein.
const { chromium } = require("playwright");
const BASE = process.argv[2] || "http://127.0.0.1:8765";
const SEITE = "EiDL_5_Aktivierungen_Netze_von_Hand";
let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  await page.goto(`${BASE}/eidl/?page=${SEITE}`);
  await page.waitForSelector("#editor", { timeout: 60000 });

  const boese = '<meta http-equiv="refresh" content="0;url=https://example.org/">';
  const code = `def relu(x):\n    raise RuntimeError('${boese}')\n` +
               "def tanh(x):\n    return x\ndef silu(x):\n    return x\ndef leaky(x):\n    return x\n";
  await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
  await page.locator('[data-role="run"]').click();

  // Auf die Rueckmeldung warten, dann Zeit lassen, falls ein refresh greifen wuerde.
  const meldung = page.locator(".assistant-messages-message").first();
  await meldung.waitFor({ timeout: 180000 }).catch(() => {});
  await page.waitForTimeout(4000);

  sagt(await meldung.count() > 0, "der Grader hat geantwortet (die Pruefung ruft `relu` wirklich auf)");
  const html = await meldung.innerHTML().catch(() => "");
  const text = await meldung.innerText().catch(() => "");

  sagt(page.url().startsWith(BASE), `der Tab ist noch auf der eigenen Seite (${page.url().slice(0, 60)})`);
  sagt((await page.locator('meta[http-equiv="refresh"]').count()) === 0, "kein <meta refresh> im DOM");
  sagt(text.includes("RuntimeError") && text.includes("meta http-equiv"),
       "der Fehlertext steht lesbar in der Meldung des Graders");
  // Die eigentliche Messung, und die, die fehlschlagen kann: escaped im HTML, nicht als Element.
  sagt(html.includes("&lt;meta"), "im HTML der Meldung steht `&lt;meta` -- der Text ist escaped");
  sagt(!/<meta[\s>]/i.test(html), "im HTML der Meldung steht kein offenes <meta-Element");

  await browser.close();
  console.log(ok ? "\nBestanden." : "\nFehlgeschlagen.");
  process.exit(ok ? 0 : 1);
})();
