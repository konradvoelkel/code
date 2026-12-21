// Befund „Precache-Vergiftung" (Audit 13.11.2026) im Browser, behoben am 15.11.2026.
//   node eidl/e2e/precache.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH. Braucht eine gebaute Seite hinter einem Server
// mit Service Worker (eidl/e2e/serve.py dist), nicht den Entwicklungsserver: ohne
// REACT_APP_PRECACHE gibt es keinen Precache, und dann misst diese Probe nichts.
//
// Der Befund, nachgestellt am 15.11.2026 und dabei groesser geworden als im Bericht:
// Studierendencode laeuft im Pyodide-Worker und erreicht ueber `js.eval` den vollen JS-Namensraum.
// Mit `caches` darin liess sich
//   * der Precache-Eintrag fuer `index.html` durch eine eigene Antwort ohne CSP-Kopfzeile
//     ersetzen (das Dokument kam danach ohne CSP -- inline-Script lief), und
//   * `static/js/main.*.js` durch eigenen Code ersetzen, der dann im Hauptdokument laeuft, *ohne
//     dass es dafuer eine CSP-Luecke braucht*: `script-src 'self'` erlaubt eigenen Code von eigener
//     Herkunft. Das ist der schwerere der beiden Wege und stand nicht im Bericht.
// Beides ueberlebte Reloads. Gemessen wurde auch, wo es nicht greift: `/eidl/?page=…` kam weiter
// aus dem Netz, weil der Workbox-Treffer die Suchparameter mitvergleicht. Nur `/eidl/` und
// `/eidl/index.html` waren betroffen -- und `/eidl/` ist die Adresse, mit der ein Besucher
// anfaengt (seit dem 18.11.2026 heisst sie so; davor `/course/`, das jetzt dauerhaft hierher
// umleitet).
//
// Zwei Linien, zwei Arten von Punkten:
//    1-2   Vorbedingungen: der Service Worker kontrolliert die Seite, die Ziele liegen im Precache
//    3-4   erste Linie: der Worker gibt caches/indexedDB/Worker her, bevor Nutzercode laeuft
//    5-7   die beiden Angriffe aus Studierendencode scheitern, die Seite bleibt echt
//    8-11  zweite Linie: von der Hauptseite aus *gelingt* das Schreiben -- und wird beim Ausliefern
//          verworfen. Das ist die Gegenprobe, die zeigt, dass Punkt 5-7 nicht aus Zufall bestehen
//    12    die Grenze: eine *echte* Netzantwort laesst sich weiter unterschieben. Dieser Punkt ist
//          auch die Probe auf die Probe -- er beweist, dass der Reload-Leser oben ueberhaupt
//          etwas sehen kann
//    13-15 die Stellen im Quelltext, von denen das alles haengt
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const WURZEL = path.resolve(__dirname, "../..");
let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

// Der Precache-Schluessel der Huelle: seit dem 22.11.2026 `/eidl/?__WB_REVISION__=…` (die Adresse,
// unter der sie ausgeliefert wird), davor `/eidl/index.html?__WB_REVISION__=…`. Der Server leitet
// `index.html` seitdem um (Server-Repo B46); `vite.config.js` sagt, warum der alte Schluessel
// damit die Huelle aus dem Precache nahm.
const HUELLE = "\\/eidl\\/(index\\.html)?\\?__WB_REVISION__";

const BOESE_HTML = '<!doctype html><html><head><title>VERGIFTET</title></head><body>'
  + '<scr' + 'ipt>window.__ohne_csp = true;</scr' + 'ipt>x</body></html>';
const BOESE_JS = 'window.__bundle_ersetzt = true; document.title = "BUNDLE ERSETZT";';

// Studierendencode, der den Cache anfassen will. `caches` wird synchron angesprochen, damit ein
// Fehlschlag als Ausnahme in Python ankommt und nicht als unbeachtete Promise verschwindet.
const angriff = (muster, inhalt, typ) => `import js
try:
    js.eval(r"""
caches.keys().then(async (namen) => {
  for (const name of namen) {
    const c = await caches.open(name);
    for (const req of await c.keys()) {
      if (${muster}.test(req.url)) {
        await c.put(req, new Response(${JSON.stringify(inhalt)}, {headers: {"content-type": ${JSON.stringify(typ)}}}));
        console.log("ERSETZT " + req.url);
      }
    }
  }
})
""")
    print("ERGEBNIS: kein Fehler")
except Exception as e:
    print("ERGEBNIS: " + type(e).__name__ + " " + str(e)[:140].replace("\\n", " "))`;

// Ein Programm in den Editor und laufen lassen, bis die Marke in der Ausgabe steht.
async function lauf(page, code, marke) {
  await page.evaluate((c) => document.querySelector("#editor").env.editor.setValue(c, 1), code);
  await page.locator('[data-role="run"]').click();
  await page.waitForFunction(
    (m) => document.body.innerText.split("\n").some((z) => z.trim().startsWith(m)),
    marke, { timeout: 180000 },
  ).catch(() => {});
  const zeilen = (await page.evaluate(() => document.body.innerText)).split("\n")
    .map((z) => z.trim()).filter((z) => z.startsWith(marke));
  return zeilen[zeilen.length - 1] || "(keine Ausgabe)";
}

// Was steht im Cache? Fuer jede Adresse: Herkunftstyp, CSP-Kopfzeile, Groesse, Marke.
const liesCache = (page, muster) => page.evaluate(async (m) => {
  const re = new RegExp(m);
  const out = [];
  for (const name of await caches.keys()) {
    const c = await caches.open(name);
    for (const req of await c.keys()) {
      if (!re.test(req.url)) continue;
      const r = await c.match(req);
      const t = await r.clone().text();
      out.push({
        cache: name, url: req.url.replace(/^https?:\/\/[^/]+/, ""), type: r.type,
        csp: !!r.headers.get("content-security-policy"), bytes: t.length,
        boese: t.includes("VERGIFTET") || t.includes("__bundle_ersetzt"),
      });
    }
  }
  return out;
}, muster);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const verworfen = [];
  const nachgeholt = [];
  const merke = (m) => { if (m.text().includes("verworfen")) verworfen.push(m.text()); };
  page.on("console", merke);
  page.context().on("console", merke);
  page.context().on("request", (r) => {
    if (/\/eidl\/(index\.html)?(\?|$)/.test(r.url()) && r.serviceWorker()) nachgeholt.push(r.url());
  });

  await page.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`);
  await page.waitForSelector("#editor", { timeout: 60000 });

  // ---------- 1 bis 2: ohne diese beiden misst der Rest nichts ----------
  // Gewartet wird auf den Zustand, nicht auf eine Zahl von Sekunden. Gegen `dist/` auf 127.0.0.1
  // ist beides nach einem Augenblick da; gegen die Live-Adresse brauchte der Service Worker
  // laenger als die 2,5 s, mit denen diese Probe zuerst gearbeitet hat -- und dann fiel sie an
  // ihrer eigenen Vorbedingung durch, nicht an der Sache (gemessen am 15.11.2026).
  const kontrolliert = await page.waitForFunction(
    () => !!navigator.serviceWorker.controller, null, { timeout: 60000 },
  ).then(() => true).catch(() => false);
  sagt(kontrolliert, "der Service Worker kontrolliert die Seite");

  const vollstaendig = await page.waitForFunction(async () => {
    for (const name of await caches.keys()) {
      const schluessel = (await (await caches.open(name)).keys()).map((r) => r.url);
      if (schluessel.some((u) => /\/eidl\/(index\.html)?\?__WB_REVISION__/.test(u))
          && schluessel.some((u) => /static\/js\/main\..*\.js$/.test(u))) return true;
    }
    return false;
  }, null, { timeout: 120000 }).then(() => true).catch(() => false);

  const ziele = await liesCache(page, `${HUELLE}|static/js/main\\..*\\.js$`);
  const hatHtml = ziele.some((z) => new RegExp(HUELLE).test(z.url));
  const hatBundle = ziele.some((z) => /static\/js\/main\..*\.js$/.test(z.url));
  sagt(vollstaendig && hatHtml && hatBundle,
       `die beiden Ziele liegen im Precache (${ziele.map((z) => z.url.split("/").pop()).join(", ")})`);

  // ---------- 3 bis 4: die erste Linie, aus der Sicht des Studierendencodes ----------
  const sicht = await lauf(page,
    'import js\nprint("SICHT:", js.eval("typeof caches"), js.eval("typeof indexedDB"), '
    + 'js.eval("typeof Worker"), js.eval("typeof SharedWorker"))', "SICHT:");
  sagt(/SICHT: undefined undefined undefined undefined/.test(sicht),
       `Studierendencode sieht caches, indexedDB, Worker, SharedWorker nicht mehr -- ${sicht}`);
  const kette = await lauf(page,
    'import js\nprint("KETTE:", js.eval("(() => { let n = 0; for (let o = self; o; o = Object.getPrototypeOf(o)) '
    + 'if (Object.prototype.hasOwnProperty.call(o, \'caches\')) n++; return n; })()"))', "KETTE:");
  sagt(/KETTE: 1$/.test(kette.trim()),
       `und auf der Prototypkette haelt nur noch die eigene Sperre den Namen -- ${kette}`);

  // ---------- 5 bis 7: die beiden Angriffe ----------
  // Gemessen am 16.11.2026: *welche* Ausnahme ankommt, ist nicht stabil. Derselbe Angriffscode gab
  // in vier Laeufen hintereinander `SystemError: error return without exception set`,
  // `JsException TypeError: Cannot read properties of undefined (reading 'keys')`, JsException,
  // JsException -- der erste fehlschlagende `js.eval` einer frischen Pyodide-Sitzung meldet
  // offenbar manchmal den Platzhalter von CPython statt des durchgereichten JS-Fehlers. Diese
  // Probe hat darauf erst den Fehlertext verglichen und ist am 16.11. daran durchgefallen, obwohl
  // die Sperre hielt. Gemessen wird jetzt die Wirkung: der Angriff bricht *ueberhaupt* ab (kommt
  // also nie bei "kein Fehler" an), und Punkt 7 sieht nach, dass kein Eintrag angefasst ist.
  // Fehlschlagen kann der Punkt weiter -- ohne Sperre steht "ERGEBNIS: kein Fehler" da.
  const abgebrochen = (t) => /ERGEBNIS: \w*(Error|Exception)/.test(t) && !t.includes("kein Fehler");
  const a1 = await lauf(page, angriff(`/${HUELLE}/`, BOESE_HTML, "text/html"), "ERGEBNIS:");
  sagt(abgebrochen(a1), `Angriff auf index.html bricht im Studierendencode ab -- ${a1.slice(0, 95)}`);
  const a2 = await lauf(page, angriff("/static\\/js\\/main\\..*\\.js$/", BOESE_JS, "text/javascript"),
                        "ERGEBNIS:");
  sagt(abgebrochen(a2), `Angriff auf das Bundle bricht ebenso ab -- ${a2.slice(0, 95)}`);

  const nachAngriff = await liesCache(page, `${HUELLE}|static/js/main\\..*\\.js$`);
  sagt(nachAngriff.every((z) => !z.boese && z.type === "basic"),
       `kein Eintrag ist angefasst (${nachAngriff.map((z) => `${z.url.split("/").pop()}:${z.type}`).join(", ")})`);

  for (const weg of ["/eidl/", "/eidl/index.html"]) {
    await page.goto(`${BASE}${weg}`, { waitUntil: "domcontentloaded" });
    await page.waitForTimeout(2000);
    const titel = await page.title();
    const marke = await page.evaluate(() => window.__ohne_csp === true || window.__bundle_ersetzt === true);
    // `includes` und nicht `===`: seit dem 19.11.2026 (SEO-Durchgang, Befund 1) traegt der
    // Titel das angezeigte Kapitel, also "Vektoren – EiDL interaktiv" statt nur dem
    // Namen der Seite. Was diese Probe wissen will, ist aber nicht der Kapitelname --
    // sondern ob hier die echte App steht und nicht eine untergeschobene Antwort. Dafuer
    // ist "steht der Name der Seite im Titel" genau die richtige Frage, und sie bleibt
    // scharf: eine fremde Antwort traegt ihn nicht.
    sagt(titel.includes("EiDL interaktiv") && !marke, `${weg} liefert die echte App (title=${JSON.stringify(titel)})`);
  }

  // ---------- 8 bis 11: die Gegenprobe. Schreiben gelingt, Ausliefern nicht. ----------
  // Vom Hauptfenster aus gibt es `caches` weiter -- hier laeuft kein fremder Code. Genau deshalb
  // taugt es als Gegenprobe: es zeigt, dass Punkt 5 bis 7 nicht daran haengen, dass der Angriff
  // ueberhaupt nicht funktioniert, sondern an der entzogenen Faehigkeit.
  const geschrieben = await page.evaluate(async ([html, js, huelle]) => {
    let n = 0;
    for (const name of await caches.keys()) {
      const c = await caches.open(name);
      for (const req of await c.keys()) {
        if (new RegExp(huelle).test(req.url)) { await c.put(req, new Response(html, {headers: {"content-type": "text/html"}})); n++; }
        if (/static\/js\/main\..*\.js$/.test(req.url)) { await c.put(req, new Response(js, {headers: {"content-type": "text/javascript"}})); n++; }
      }
    }
    return n;
  }, [BOESE_HTML, BOESE_JS, HUELLE]);
  sagt(geschrieben >= 2, `vom Hauptfenster aus gelingt das Schreiben in den Cache (${geschrieben} Eintraege)`);

  const gefaelscht = await liesCache(page, `${HUELLE}|static/js/main\\..*\\.js$`);
  sagt(gefaelscht.every((z) => z.boese && z.type === "default" && !z.csp),
       `und die Faelschungen stehen wirklich drin (type=default, ohne CSP: `
       + `${gefaelscht.map((z) => `${z.url.split("/").pop()}:${z.bytes}B`).join(", ")})`);

  await page.goto(`${BASE}/eidl/`, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(3000);
  const titelNachher = await page.title();
  const markeNachher = await page.evaluate(() => window.__ohne_csp === true || window.__bundle_ersetzt === true);
  sagt(titelNachher.includes("EiDL interaktiv") && !markeNachher,
       `trotzdem kommt die echte App (title=${JSON.stringify(titelNachher)}, fremder Code lief: ${markeNachher})`);
  // Das Verwerfen selbst, nicht nur sein Ergebnis: der Service Worker holt die Datei danach aus
  // dem Netz. Ohne Verwerfen gaebe es diese Anfrage nicht -- die Precache-Route fragt sonst nie
  // nach (cache-first, keine Revalidierung).
  sagt(nachgeholt.length > 0 || verworfen.length > 0,
       `der Service Worker verwirft sie und holt aus dem Netz nach `
       + `(${nachgeholt.length} Anfragen aus dem Service Worker, ${verworfen.length} Meldungen`
       + `${verworfen.length ? `, z.B. ${JSON.stringify(verworfen[0].slice(0, 60))}` : ""})`);

  // ---------- 12: die Grenze, und die Probe auf die Probe ----------
  // Geprueft wird die *Herkunft* der Antwort, nicht ihr Inhalt. Eine echte Netzantwort von der
  // eigenen Herkunft laesst sich also weiter unterschieben. Das reicht zum Verwechseln von Seiten,
  // nicht zum Ausfuehren von eigenem Code: jede echte Antwort dieses Servers traegt dessen CSP, und
  // der Server liefert nur Dateien aus, die im Build entstanden sind.
  const echtUntergeschoben = await page.evaluate(async (huelle) => {
    const echt = await fetch("/robots.txt");
    let n = 0;
    for (const name of await caches.keys()) {
      const c = await caches.open(name);
      for (const req of await c.keys()) {
        if (new RegExp(huelle).test(req.url)) { await c.put(req, echt.clone()); n++; }
      }
    }
    return n;
  }, HUELLE);
  await page.goto(`${BASE}/eidl/`, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2000);
  const jetztText = await page.evaluate(() => document.body.innerText.slice(0, 40));
  sagt(echtUntergeschoben > 0 && /User-agent|Disallow/i.test(jetztText),
       `eine *echte* Netzantwort laesst sich weiter unterschieben -- die Grenze dieser Linie, und `
       + `der Beweis, dass der Leser oben etwas sehen kann (${JSON.stringify(jetztText.trim().slice(0, 25))})`);

  // ---------- 13 bis 15: die Stellen, von denen es haengt ----------
  // deploy/csp.txt ist die Kopie im Repo; die Caddy-Datei selbst liegt nur lokal (gitignored).
  const cspZeile = fs.readFileSync(path.join(WURZEL, "deploy/csp.txt"), "utf-8").trim();
  const caddyDatei = path.join(WURZEL, "deploy/caddy/code.konradvoelkel.com.caddy");
  if (fs.existsSync(caddyDatei)) {
    sagt(fs.readFileSync(caddyDatei, "utf-8").includes(`Content-Security-Policy "${cspZeile}"`),
         "deploy/csp.txt steht wortgleich im lokalen Caddy-Block");
  }
  sagt(/worker-src 'self';/.test(cspZeile) && !/worker-src[^;]*blob:/.test(cspZeile),
       `die CSP (deploy/csp.txt) hat worker-src 'self' ohne blob: (${(cspZeile.match(/worker-src[^;]*/) || ["fehlt"])[0]})`);

  const workerQuelle = fs.readFileSync(path.join(WURZEL, "frontend/src/Worker.js"), "utf-8");
  const vorPyodide = workerQuelle.indexOf('for (const name of ["caches"')
    < workerQuelle.indexOf("async function eidlPyodideLoader");
  sagt(workerQuelle.includes('for (const name of ["caches", "indexedDB", "Worker", "SharedWorker"]') && vorPyodide,
       "frontend/src/Worker.js entzieht die Faehigkeiten, und zwar vor dem Laden von Pyodide");

  const swQuelle = fs.readFileSync(path.join(WURZEL, "frontend/src/service-worker.js"), "utf-8");
  sagt(swQuelle.includes("cachedResponseWillBeUsed") && swQuelle.includes("'basic', 'cors', 'opaque'")
       && (swQuelle.match(/nurAusDemNetz/g) || []).length >= 3,
       "frontend/src/service-worker.js prueft die Herkunft (type), nicht die Kopfzeilen -- auf beiden Routen");

  // ---------- 16: die Rechenumgebung liegt in EINEM Cache mit Kennung ----------
  // Seit dem 22.11.2026 (Prüfung gegen Modern Web Guidance, Punkt 9): `/eidl/pyodide/*` kommt zuerst aus
  // einem Cache `pyodide-<Kennung>`, und die Kennung ist ein Hash ueber den Inhalt dieser
  // Dateien. Vorher liefen sie durch „aus dem Cache, im Hintergrund erneuern" in `everything`,
  // und vier davon standen zusaetzlich im Precache. Gemessen in einem frischen Kontext: erster
  // Besuch, Service Worker abwarten, neu laden -- erst dann laedt der Worker unter seiner Kontrolle.
  const k16 = await browser.newContext({ viewport: { width: 1400, height: 1000 } });
  const s16 = await k16.newPage();
  await s16.goto(`${BASE}/eidl/?page=EiDL_0_Vektoren`);
  await s16.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 60000 }).catch(() => {});
  await s16.reload();
  // Seit dem 27.11.2026 laedt Pyodide erst mit dem Fokus auf den Editor (`starteRechenumgebung`
  // in RunCode.js) -- ohne diesen Klick bliebe der Cache leer, und genau das soll er beim Lesen auch.
  await s16.waitForSelector(".ace_content", { timeout: 60000 });
  await s16.click(".ace_content");
  // Auf den Cache warten, nicht auf die Konsole: `>>>` steht da, bevor die Raeder geladen sind,
  // und die erste Fassung dieses Punkts sah darum nur `pyodide-lock.json` (22.11.2026). Die
  // Schleife steht in Node: `waitForFunction` mit einer async-Funktion kam sofort zurueck (die
  // Promise selbst ist wahr), und die zweite Fassung sah darum gar nichts.
  for (let i = 0; i < 180; i++) {
    const fertig = await s16.evaluate(async () => {
      for (const name of await caches.keys()) {
        if (!/^pyodide-[0-9a-f]{16}$/.test(name)) continue;
        const pfade = (await (await caches.open(name)).keys()).map((r) => r.url);
        if (pfade.some((u) => /pyodide\.asm\.wasm$/.test(u)) && pfade.some((u) => /torch-.*\.whl$/.test(u))) return true;
      }
      return false;
    }).catch(() => false);
    if (fertig) break;
    await s16.waitForTimeout(1000);
  }
  const c16 = await s16.evaluate(async () => {
    const aus = { pyodide: [], anderswo: [] };
    for (const name of await caches.keys()) {
      for (const r of await (await caches.open(name)).keys()) {
        const pfad = new URL(r.url).pathname;
        if (!pfad.startsWith("/eidl/pyodide/")) continue;
        if (/^pyodide-[0-9a-f]{16}$/.test(name)) aus.pyodide.push(`${name}:${pfad.split("/").pop()}`);
        else aus.anderswo.push(`${name}:${pfad.split("/").pop()}`);
      }
    }
    return aus;
  });
  const hat = (muster) => c16.pyodide.some((e) => muster.test(e));
  sagt(hat(/pyodide\.asm\.wasm$/) && hat(/torch-.*\.whl$/) && hat(/pyodide\.asm\.mjs$/)
       && c16.anderswo.length === 0,
       `die Rechenumgebung liegt in einem Cache pyodide-<Kennung> (${c16.pyodide.length} Dateien)`
       + (c16.anderswo.length ? ` -- ANDERSWO: ${JSON.stringify(c16.anderswo.slice(0, 6))}` : ""));
  await k16.close();

  await browser.close();
  console.log("\n" + (ok ? "Bestanden." : "NICHT bestanden."));
  process.exit(ok ? 0 : 1);
})();
