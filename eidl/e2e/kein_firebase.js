// Befund „Firebase-Rueckfall" (Audit 13.11.2026) im Browser: meldet die Seite jemanden bei
// futurecoder.io an?
//   node eidl/e2e/kein_firebase.js [BASE_URL]
// playwright wie in e2e_browser.js ueber NODE_PATH.
//
// Warum es diese Probe ueberhaupt braucht, obwohl scripts/pruefe_firebase.py den Build abbricht:
// jene Pruefung misst die *Eingabe* (die Umgebung, die CRA sehen wird). Ob im Ergebnis wirklich
// nichts passiert, kann sie nicht wissen; es entscheidet sich zur Laufzeit.
//
// Seit dem 16.11.2026 liegt das SDK auch nicht mehr im Bundle (Abhängigkeitsabbau, Stufe C,
// Schritt 4: `craco.config.js` leitet firebase/app, firebase/auth und
// react-firebaseui/StyledFirebaseAuth auf Ersatzmodule um). Bis dahin stand es vollstaendig darin,
// `signInAnonymously` und `identitytoolkit` eingeschlossen, weil die Importe statisch sind. Dass es
// weg ist, prueft jetzt `pruefe_firebase.py` am fertigen Bundle. Hier wird die andere Haelfte
// gemessen: dass die Seite deswegen nicht kaputt ist -- die Ersatzmodule *werfen*, wenn sie doch
// aufgerufen werden, also waere ein unerreichbar geglaubter Zweig jetzt eine Fehlerseite.
//
// Gemessen werden drei Spuren einer anonymen Anmeldung, zwei davon unabhaengig vom Netz:
//   1. eine Anfrage an einen Firebase-/Google-Host,
//   2. die IndexedDB-Datenbank `firebaseLocalStorageDb` (legt die Auth-Persistenz beim Start an),
//   3. ein localStorage-Schluessel `firebase:…`.
// 2 und 3 sind der Punkt: unter der CSP der Produktion (`connect-src 'self'`) wuerde die Anfrage
// geblockt, und eine Probe, die nur auf Anfragen schaut, saehe dann „alles ruhig" -- obwohl die
// Anmeldung versucht wurde und nur die zweite Linie gehalten hat.
//
// Punkt 7 ist die Gegenprobe am selben Ort: die Probe legt die Spuren selbst an und verlangt, dass
// dieselben Leser sie dann finden. Ohne ihn koennte diese Probe nicht fehlschlagen -- genau der
// Fehler, den xss_rueckmeldung.js am 13.11.2026 gemacht hat.
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8765";
const SEITE = "EiDL_0_Vektoren";
let ok = true;
const sagt = (gut, t) => { if (!gut) ok = false; console.log(`${gut ? "✓" : "✗"} ${t}`); };

// Hosts, an die diese Seite nie etwas schicken darf.
const VERBOTEN = /(^|\.)(firebaseio\.com|firebaseapp\.com|googleapis\.com|google-analytics\.com|analytics\.google\.com|gstatic\.com|firebase\.com)$/i;

// Die beiden Leser, die auch die Gegenprobe benutzt.
const liesSpuren = async (page) => page.evaluate(async () => {
  const dbs = (await (indexedDB.databases ? indexedDB.databases() : Promise.resolve([])))
    .map((d) => d.name).filter(Boolean);
  const schluessel = Object.keys(window.localStorage);
  return {
    datenbanken: dbs.filter((n) => /firebase/i.test(n)),
    localStorage: schluessel.filter((k) => /^firebase[:.]/i.test(k)),
  };
});

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const eigen = new Set(["127.0.0.1", "localhost", new URL(BASE).hostname]);
  const fremd = new Set();
  const verboten = new Set();
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (!u.protocol.startsWith("http")) return;
    if (VERBOTEN.test(u.hostname)) verboten.add(u.hostname);
    else if (!eigen.has(u.hostname)) fremd.add(u.hostname);
  });

  await page.goto(`${BASE}/eidl/?page=${SEITE}`);
  await page.waitForSelector("#editor", { timeout: 60000 });

  // Eine Aufgabe wirklich loesen: die Anmeldung haengt im Upstream am Speichern des Fortschritts,
  // und der wird erst geschrieben, wenn ein Schritt besteht. Eine Probe, die nur die Seite oeffnet,
  // liesse genau den Weg aus, um den es geht.
  await page.evaluate(() => document.querySelector("#editor").env.editor.setValue(
    "def hadamard(v, w):\n    return v * w\nresult = hadamard(v, w)", 1));
  await page.locator('[data-role="run"]').click();
  await page.waitForSelector("text=Über welche Achse wird summiert?", { timeout: 180000 })
    .catch(() => {});
  await page.waitForTimeout(3000);

  sagt(await page.locator("text=Über welche Achse wird summiert?").count() > 0,
       "die Aufgabe wurde wirklich geloest (der Fortschritt haette jetzt etwas zu speichern)");

  const spuren = await liesSpuren(page);
  sagt(verboten.size === 0,
       `keine Anfrage an Firebase oder Google: ${verboten.size === 0 ? "keine" : [...verboten].join(", ")}`);
  sagt(fremd.size === 0,
       `ueberhaupt kein fremder Host: ${fremd.size === 0 ? "keine" : [...fremd].join(", ")}`);
  sagt(spuren.datenbanken.length === 0,
       `keine Firebase-Datenbank in IndexedDB: ${spuren.datenbanken.join(", ") || "keine"}`);
  sagt(spuren.localStorage.length === 0,
       `kein firebase:-Schluessel im localStorage: ${spuren.localStorage.join(", ") || "keiner"}`);

  // Der Fortschritt liegt stattdessen lokal (localforage): auch das eine Aussage, keine Vermutung.
  const lokal = await page.evaluate(async () => (await (indexedDB.databases
    ? indexedDB.databases() : Promise.resolve([]))).map((d) => d.name).filter(Boolean));
  sagt(lokal.length > 0, `der Fortschritt liegt lokal: IndexedDB haelt ${lokal.join(", ") || "nichts"}`);

  // ---------- die Anmeldeflaeche: nicht da, und die Seite trotzdem heil ----------
  // Seit Stufe C Schritt 4 liegt `react-firebaseui` nicht mehr im Bundle, und das Ersatzmodul
  // wirft beim Rendern. `HeaderLoginInfo` kommt dort nie hin (es gibt bei `disableLogin` vorher
  // `null` zurueck), und genau das wird hier gemessen statt geglaubt: kein Anmeldeknopf, kein
  // Abmeldeknopf, keine Fehlerseite.
  //
  // Hier stand bis zum 18.11.2026 die Gegenprobe „beide Beschriftungen stehen im Bundle, die
  // Probe koennte also fehlschlagen". Sie ruhte darauf, dass webpack die Texte aus `terms.json`
  // mitnahm, obwohl sie niemand rendert. Vite nimmt sie **nicht** mit (Stufe B): der Zweig hinter
  // `disableLogin` faellt zur Bauzeit weg, und mit ihm die beiden Zeichenketten. Gemessen am
  // gebauten Buendel: 0 Treffer fuer „Anmelden", „Abmelden" und „Registrieren", bei 1 Treffer
  // fuer „Einstellungen" -- die Sprache ist also da, die Anmeldung nicht. Aus der Gegenprobe ist
  // damit eine Aussage geworden, und sie ist die staerkere: nicht „die Knoepfe sind nicht zu
  // sehen", sondern „ihre Beschriftungen werden gar nicht erst ausgeliefert". Dass diese Probe
  // ueberhaupt fehlschlagen kann, zeigt weiter unten die Gegenprobe mit den gelegten Knoepfen.
  const imBundle = await page.evaluate(async () => {
    const quelle = [...document.querySelectorAll("script[src]")].map((s) => s.src)
      // Der Inhaltshash war unter webpack hexadezimal, unter Vite ist er base64-artig
      // (18.11.2026, Stufe B) -- darum der weitere Zeichensatz. Genau hier ist diese Probe beim
      // Umstieg zuerst durchgefallen, und zwar in ihrer eigenen Gegenprobe: sie fand das Bundle
      // nicht mehr und meldete `null`, statt stillschweigend gruen zu bleiben.
      .find((s) => /\/static\/js\/main\.[A-Za-z0-9_-]+\.js$/.test(s));
    if (!quelle) return null;
    const text = await (await fetch(quelle)).text();
    return {anmelden: text.includes("Anmelden / Registrieren"), abmelden: text.includes("Abmelden")};
  });
  sagt(imBundle && !imBundle.anmelden && !imBundle.abmelden,
       `keine der beiden Anmelde-Beschriftungen steht im Buendel: ${JSON.stringify(imBundle)}`);

  sagt((await page.getByRole("button", {name: /Anmelden \/ Registrieren/}).count()) === 0,
       "kein Anmeldeknopf in der Kopfzeile");

  // Das Menue aufklappen: dort steht im Upstream der Abmeldeknopf, und zwar hinter `!disableLogin`.
  await page.locator("button.btn-sm.btn-outline-secondary").first().click();
  await page.waitForTimeout(400);
  const menue = page.locator(".menu-popup");
  sagt((await menue.count()) === 1 && (await menue.getByRole("button", {name: /Einstellungen/}).count()) === 1,
       "das Menue ist wirklich offen (Einstellungen steht darin)");
  sagt((await menue.getByRole("button", {name: /Abmelden/}).count()) === 0,
       "und kein Abmeldeknopf darin");
  sagt((await page.getByText(/schiefgegangen|went wrong/i).count()) === 0,
       "keine Fehlerseite -- kein Ersatzmodul ist aufgerufen worden");

  // Und die Gegenprobe dazu, an derselben Stelle wie Punkt 7: dieselben Sucher, kuenstlich
  // gelegte Knoepfe. „Kein Anmeldeknopf" ist sonst nur die Aussage, dass ein Sucher nichts
  // gefunden hat -- und das sagt auch ein kaputter Sucher.
  await page.evaluate(() => {
    for (const [wo, text] of [[".navbar", "Anmelden / Registrieren"], [".menu-popup", "Abmelden"]]) {
      const knopf = document.createElement("button");
      knopf.textContent = text;
      document.querySelector(wo).appendChild(knopf);
    }
  });
  const anmelden = await page.getByRole("button", {name: /Anmelden \/ Registrieren/}).count();
  const abmelden = await menue.getByRole("button", {name: /Abmelden/}).count();
  sagt(anmelden === 1 && abmelden === 1,
       `Gegenprobe: gelegte Knoepfe werden gefunden (Anmelden ${anmelden}, Abmelden ${abmelden})`);

  await page.keyboard.press("Escape");
  await page.waitForTimeout(300);

  // ---------- 7: die Gegenprobe. Dieselben Leser, kuenstlich gelegte Spuren. ----------
  await page.evaluate(() => new Promise((fertig) => {
    window.localStorage.setItem("firebase:authUser:AIzaProbe:[DEFAULT]", "{}");
    const anfrage = indexedDB.open("firebaseLocalStorageDb", 1);
    anfrage.onsuccess = anfrage.onerror = anfrage.onblocked = () => fertig();
    anfrage.onupgradeneeded = () => {};
  }));
  const gelegt = await liesSpuren(page);
  sagt(gelegt.datenbanken.length === 1 && gelegt.localStorage.length === 1,
       `Gegenprobe: gelegte Spuren werden gefunden (${gelegt.datenbanken.join(",")} / ${gelegt.localStorage.join(",")})`);

  await browser.close();
  console.log(ok ? "\nBestanden." : "\nNICHT bestanden.");
  process.exit(ok ? 0 : 1);
})();
