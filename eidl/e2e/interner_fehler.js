// Seit dem 21.12.2026 ist `sentry_sdk` keine Abhaengigkeit mehr; was unten steht, ist die
// Vorgeschichte. Stufe G (16.11.2026): `sentry_sdk` liegt nicht mehr im ausgelieferten
// `python_core.tar`, und der Fehlerweg traegt ohne es. Diese Probe misst den Weg, nicht das Paket
// -- dass es nicht im Tar liegt, prueft `scripts/pruefe_sentry.py` am Archiv selbst.
//   node eidl/e2e/interner_fehler.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// Der Anlass war nicht Sparsamkeit, sondern ein Befund. `core/utils.py:internal_error_result()`
// haengte an jede Fehlerantwort ein `sentry_event`, gebaut von `get_exception_event()`, das
// `sentry_sdk` als Formatierer benutzte (eigener `transport`, verschickt wurde nichts). Gelesen hat
// es genau eine Zeile, `frontend/src/RunCode.js`, die es an `Sentry.captureEvent` uebergibt --
// ohne REACT_APP_SENTRY_DSN eine leere Funktion aus `sentry_aus.jsx`. Im Browser ging dieser
// Import aber gar nicht: `sentry_sdk/transport.py` macht `import ssl`, und `ssl` ist in Pyodide
// nicht mitgeliefert. Am 16.11.2026 im gebauten Baum gemessen, so sah es aus:
//
//     KeyError: 'EiDL_0_Vektoren'            <- der echte Fehler
//     During handling of the above exception, another exception occurred:
//     ...
//     File "/tmp/core/utils.py", line 299, in internal_error_result
//         sentry_event=get_exception_event(),
//     ModuleNotFoundError: No module named 'ssl'
//     The module 'ssl' is unvendored from the Python standard library in the Pyodide distribution.
//
// Die Fehlerbehandlung war also selbst ein Fehler: sie flog aus `catch_internal_errors` heraus,
// kam als `PythonError` im JavaScript an und wurde nur deshalb ueberhaupt angezeigt, weil
// `runCode()` ein zweites Netz hat. Studierende sahen einen doppelten Traceback samt
// micropip-Ratschlag. Das SDK lag mit 150 Dateien und 1 049 kB im Tar und war nicht benutzbar.
//
// Ausgelöst wird der Weg aus dem Editor, mit den Mitteln, die Studierende auch haben:
// `core.text.pages` leeren laesst `check_entry` am Ende mit einem KeyError auf
// `pages[entry["page_slug"]]` hereinfallen -- ein echter interner Fehler auf demselben Weg, den ein
// Programmfehler nehmen wuerde, und keine nachgestellte Meldung. Der Block kommt zuletzt, weil er
// den Worker kaputt macht; danach wird neu geladen und nachgesehen, dass nichts haengen blieb.
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const SEITE = "EiDL_0_Vektoren";
const LOESUNG = "def hadamard(v, w):\n    return v * w\nresult = hadamard(v, w)";
const BESTANDEN = "Über welche Achse wird summiert?";

let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

const VERBOTEN = /(^|\.)(sentry\.io|ingest\.sentry\.io|firebaseio\.com|googleapis\.com)$/i;

const tippen = async (page, code) => {
  await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
  await page.locator('[data-role="run"]').click();
};

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const konsole = [];
  page.on("console", (m) => m.type() === "error" && konsole.push(m.text()));
  const eigen = new Set(["127.0.0.1", "localhost", new URL(BASE).hostname]);
  const fremd = new Set();
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (!u.protocol.startsWith("http")) return;
    if (VERBOTEN.test(u.hostname) || !eigen.has(u.hostname)) fremd.add(u.hostname);
  });

  const text = () => page.evaluate(() => document.body.innerText);
  const interneMeldung = async () => /schiefgegangen|went wrong/i.test(await text());

  await page.goto(`${BASE}/eidl/?page=${SEITE}`);
  await page.waitForSelector("#editor", { timeout: 60000 });

  // 1. Der Leser muss erst „nein" sagen koennen, sonst messen die Punkte danach nichts.
  sagt(!(await interneMeldung()),
       "vorher steht keine interne Fehlermeldung da (sonst misst der Rest nichts)");

  // 2. Eine richtige Loesung geht durch: der gewoehnliche Weg ist heil.
  await tippen(page, LOESUNG);
  await page.waitForSelector(`text=${BESTANDEN}`, { timeout: 180000 }).catch(() => {});
  sagt((await page.locator(`text=${BESTANDEN}`).count()) > 0,
       "eine richtige Loesung besteht weiter (der Grader laeuft)");

  // 3. Liegt das SDK im Tar, das dieser Browser wirklich geladen hat? `find_spec` fuehrt das Modul
  //    nicht aus -- es antwortet genau auf die Frage „steht es auf sys.path", und nicht auf
  //    „laesst es sich importieren". (Importieren scheitert in Pyodide auch dann, wenn es dort
  //    liegt, naemlich an `ssl`; ein Punkt auf `import sentry_sdk` haette also vor und nach
  //    Stufe G bestanden und nichts gemessen. Genau so ist diese Probe zuerst geschrieben worden.)
  // Die Marke wird zur Laufzeit zusammengesetzt, damit der Ausdruck unten nicht die Programmzeile
  // selbst findet: das Terminal zeigt den Quelltext mit an, und ein wortgleiches `SENTRY_SPEC` im
  // `print` haette den Leser auf seine eigene Frage antworten lassen.
  await tippen(page, 'import importlib.util as u\nprint("SENTRY" + "_SPEC", u.find_spec("sentry_sdk") is not None)\nresult = 1');
  await page.waitForSelector("text=/SENTRY_SPEC (True|False)/", { timeout: 120000 }).catch(() => {});
  const spec = await text();
  const antwort = (spec.split("\n").find((z) => /SENTRY_SPEC (True|False)/.test(z)) || "(keine Antwort)").trim();
  sagt(/SENTRY_SPEC False/.test(spec),
       `das Tar dieses Browsers kennt kein sentry_sdk: „${antwort}“`);
  sagt(!(await interneMeldung()), "und diese Frage allein loest keinen internen Fehler aus");

  // 4. Jetzt der Fehlerweg selbst.
  const vorherKonsole = konsole.length;
  await tippen(page, "import core.text\ncore.text.pages.clear()\nresult = 1");
  await page.waitForSelector("text=/schiefgegangen|went wrong/i", { timeout: 120000 }).catch(() => {});
  const nachher = await text();

  sagt(/schiefgegangen|went wrong/i.test(nachher),
       "ein interner Fehler bringt die interne Fehlermeldung");
  sagt(/Das können Sie tun|You can try/i.test(nachher),
       "mit den Vorschlaegen darunter (die Erklaerung wird wirklich gerendert)");
  sagt(/KeyError/.test(nachher),
       `der echte Fehler steht lesbar da: „${(nachher.split("\n").find((z) => /KeyError/.test(z)) || "").trim().slice(0, 80)}“`);

  // Das sind die beiden Punkte, die vor Stufe G durchgefallen sind.
  sagt(!/No module named 'ssl'|unvendored/.test(nachher),
       "und nicht der Fehler der Fehlerbehandlung selbst (kein fehlendes `ssl`)");
  sagt(!/During handling of the above exception/.test(nachher),
       "kein zweiter Traceback hinter dem ersten");

  const neueFehler = konsole.slice(vorherKonsole);
  const durchgefallen = neueFehler.filter((z) => /PythonError|sentry_sdk|No module named/.test(z));
  sagt(durchgefallen.length === 0,
       `die Fehlerantwort kommt heil im JavaScript an${durchgefallen.length ? `: ${durchgefallen[0].slice(0, 140)}` : ""}`);

  sagt(!/gemeldet|been reported/i.test(nachher),
       "die Seite verspricht nicht, den Fehler gemeldet zu haben (es gibt kein Sentry)");
  sagt((await page.locator(".navbar").count()) === 1,
       "die Navigation steht noch -- es ist die Meldung im Terminal, nicht die Fehlergrenze");
  sagt(fremd.size === 0,
       `ueberhaupt kein fremder Host, auch jetzt nicht: ${[...fremd].join(", ") || "keiner"}`);

  // 5. Und dass der interne Fehler nichts Dauerhaftes hinterlassen hat.
  await page.goto(`${BASE}/eidl/?page=${SEITE}`);
  await page.waitForSelector("#editor", { timeout: 60000 });
  await tippen(page, LOESUNG);
  await page.waitForSelector(`text=${BESTANDEN}`, { timeout: 180000 }).catch(() => {});
  sagt((await page.locator(`text=${BESTANDEN}`).count()) > 0,
       "nach dem Neuladen besteht dieselbe Loesung wieder (nichts blieb haengen)");

  await browser.close();
  console.log(ok ? "\nBestanden." : "\nNICHT bestanden.");
  process.exit(ok ? 0 : 1);
})();
