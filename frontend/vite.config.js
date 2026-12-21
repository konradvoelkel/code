// Der Build dieser Seite (Abhängigkeitsabbau, Stufe B: Vite statt Create React App).
//
// Diese Datei ersetzt `craco.config.js` und damit `react-scripts`. Der Grund steht in §D und §O:
// von den 1 170 Paketnamen im Lock hingen 1 054 nur an der CRA-Werkzeugkette, und **alle 60**
// Schwachstellenbefunde sassen dort -- 56 unter `react-scripts`, die vier uebrigen unter
// `@craco/craco`, `@pyodide/webpack-plugin`, `copy-webpack-plugin` und `esbuild`. Einzeln zu
// beheben war davon nichts; die Werkzeugkette zu wechseln raeumt alles auf einmal.
//
// Leitlinie beim Umbau, und sie ist der Grund fuer die meisten Zeilen hier: **die Dateien unter
// `src/` bleiben unangetastet.** Sie gehoeren dem Upstream, und jede Zeile, die wir dort aendern,
// kostet bei der naechsten Zusammenfuehrung. Darum:
//
//   * `define` ersetzt `process.env.REACT_APP_*` und `PUBLIC_URL` weiter zur Bauzeit, statt die
//     zehn Dateien auf `import.meta.env.VITE_*` umzuschreiben. Das haelt ausserdem die
//     Zweig-Entfernung am Leben, auf der Stufe C ruht: `import("firebase/analytics")` faellt samt
//     Chunk aus dem Build, weil sein Zweig an einer zur Bauzeit ersetzten Variablen haengt.
//   * `resolve.alias` traegt dieselben Umleitungen wie vorher `craco.config.js`.
//   * Die Ausgabepfade bleiben `static/js/`, `static/css/` und `static/media/` -- nicht aus
//     Nostalgie, sondern weil `scripts/pruefe_baum.py`, `pruefe_buendel.py`, `pruefe_firebase.py`,
//     `pruefe_lizenzen.py`, die Caddy-Regeln (`/eidl/static/*` ist `immutable`) und acht
//     Browser-Proben diese Pfade kennen.
import crypto from "crypto";
import fs from "fs";
import path from "path";
import {fileURLToPath} from "url";
import {defineConfig, loadEnv} from "vite";
import react from "@vitejs/plugin-react";
import {VitePWA} from "vite-plugin-pwa";
import {kapitelPfad, kapitelSeite, vorabHuelle, vorabKapitel} from "./vorrendern.mjs";

const hier = path.dirname(fileURLToPath(import.meta.url));

// Die Umgebungsvariablen, die der Quelltext liest (gezaehlt mit `grep -rhoE "process\.env\.[A-Za-z_]+"`).
// Vite reicht von sich aus nur `VITE_*` durch; diese Liste ist die Bruecke, und sie ist
// ausdruecklich aufgezaehlt, damit eine neue Variable hier vorbeikommt.
const DURCHGEREICHT = [
  "REACT_APP_DISABLE_FIREBASE",
  "REACT_APP_DISABLE_LOGIN",
  "REACT_APP_LANGUAGE",
  "REACT_APP_PRECACHE",
  "REACT_APP_SENTRY_DSN",
  "REACT_APP_USE_FIREBASE_EMULATORS",
];

export default defineConfig(({mode}) => {
  // Leeres Praefix: `loadEnv` liest `.env.production` samt `REACT_APP_*`. Die Shell schlaegt die
  // Datei -- genau wie bei CRA, und genau darum prueft `scripts/pruefe_firebase.py` die *Eingabe*.
  const datei = loadEnv(mode, hier, "");
  const umgebung = {...datei, ...process.env};

  // Die Herkunft fuer `canonical` und Open Graph, gelesen aus `deploy/site.env` -- der Datei, die
  // auch Impressum, Startseite und robots.txt speist. Eine zweite Kopie waere eine Luege in
  // Wartestellung (Playbook §3.11).
  const siteEnv = fs.readFileSync(path.resolve(hier, "../deploy/site.env"), "utf8");
  const herkunft = (siteEnv.match(/^SITE_ORIGIN=(.*)$/m)?.[1] || "").trim().replace(/\/$/, "");
  if (!herkunft) throw new Error("vite.config.js: SITE_ORIGIN fehlt in deploy/site.env");

  // Das `Course`-Schema der Huelle (SEO-Durchgang 19.11.2026, Befund 2). Es lag auf der
  // STARTSEITE, und `/eidl/` -- die Adresse, die der Kurs wirklich ist und auf die jeder Link
  // zeigt -- trug keines. Jetzt tragen beide Seiten denselben Knoten: gleiches `@id`, gleiche
  // `url`, gleiche Beschreibung. Zwei Knoten mit demselben `@id` sind fuer ein Schema EIN Ding,
  // von zwei Seiten genannt; zwei Knoten mit demselben Namen und verschiedenen Adressen waeren
  // zwei Kurse.
  //
  // Die Werte stehen in `../deploy/kurs.json` -- derselben Datei, aus der
  // `deploy/site_texte.py` das Schema der Startseite baut. Eine zweite Kopie hier, in einer
  // anderen Sprache, waere eine Luege in Wartestellung (Playbook §3.11). Warum dort und nicht
  // in `src/navigation.json`, wo die Adressen stehen: `kurs.json` sagt es, samt der Messung,
  // die die naheliegende Begruendung widerlegt.
  //
  // `hasPart` kommt aus dem BUCHINDEX und ist darum nicht aufgezaehlt: die Kapitel aendern sich
  // mit dem Korpus. Genannt werden Name und Adresse, nicht die Beschreibungen -- die kosten
  // jeden Besucher Bytes, und vollstaendig stehen sie in `dist/llms.txt`. Die erste Seite fehlt
  // absichtlich: sie IST `/eidl/`, also der Kurs selbst und kein Teil davon.
  const kurs = JSON.parse(fs.readFileSync(path.resolve(hier, "../deploy/kurs.json"), "utf8"));
  // Titel und Beschreibung der Huelle (23.11.2026, erstes SEO-Audit, Befund 6) aus
  // `src/navigation.json`, dem Eintrag `/eidl/`. Dieselben Werte setzt die App, wenn sie die erste
  // Seite zeigt (`buch_index`: `kopftitel`, `beschreibung`, geschrieben von
  // `scripts/generate_static_files.py`). Vorher stand hier fest ein Titel, und die App ersetzte
  // ihn durch „Willkommen zu EiDL interaktiv" -- den Titel, den eine Suchmaschine nach dem Rendern
  // sieht und der kein Suchwort traegt. Und die Beschreibung stand zweimal verschieden da
  // (`description` und `og:description`, diese mit „basierend auf futurecoder").
  const huelle = JSON.parse(fs.readFileSync(path.resolve(hier, "src/navigation.json"), "utf8"))
    .seiten.find((s) => s.pfad === "/eidl/");
  if (!huelle?.kopftitel || !huelle?.beschreibung) {
    throw new Error("vite.config.js: src/navigation.json nennt fuer /eidl/ keinen kopftitel oder keine beschreibung");
  }
  const html_ = (t) => t.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const buchIndexDatei = path.resolve(hier, "src/book/buch_index.json.load_by_url");
  if (!fs.existsSync(buchIndexDatei)) {
    throw new Error("vite.config.js: " + buchIndexDatei + " fehlt -- erst "
      + "`scripts/generate_static_files.py` laufen lassen, sonst waere das Course-Schema "
      + "ein Kurs ohne Kapitel.");
  }
  const buchIndex = JSON.parse(fs.readFileSync(buchIndexDatei, "utf8"));
  const kapitel = buchIndex.pageSlugsList.slice(1);
  // Die Person, auf die Kurs, Kapitel und Website zeigen, und der juengste Stand eines Kapitels
  // (erstes SEO-Audit, Befunde 11 und 14). Dieselben Werte schreibt `deploy/site_texte.py`.
  const person = `${herkunft}/ueber/#autor`;
  const kursStand = kapitel.map((s) => buchIndex.pages[s].stand).filter(Boolean).sort().pop() || null;
  if (kapitel.length === 0) throw new Error("vite.config.js: der Buchindex nennt keine Kapitel.");
  const schema = {
    "@context": "https://schema.org",
    "@type": "Course",
    "@id": `${herkunft}/eidl/#kurs`,
    name: kurs.name,
    description: kurs.beschreibung,
    url: `${herkunft}/eidl/`,
    inLanguage: "de",
    isAccessibleForFree: true,
    teaches: kurs.lehrt,
    license: kurs.lizenz,
    // Mit `@id` und Adresse, wie auf der Startseite (`deploy/site_texte.py`; erstes SEO-Audit, Befund 14).
    provider: {"@type": "Person", "@id": person, name: kurs.anbieter, url: `${herkunft}/ueber/`,
      sameAs: kurs.anbieter_sameAs},
    // Urheber wie an jedem Kapitel (27.11.2026, zweites SEO-Audit): der Kurs hatte nur `provider`.
    creator: {"@id": person},
    ...(kursStand ? {dateModified: kursStand} : {}),
    hasCourseInstance: {
      "@type": "CourseInstance",
      courseMode: "online",
      inLanguage: "de",
      isAccessibleForFree: true,
    },
    // Name und Adresse, sonst nichts: `inLanguage` und die Art stehen schon am Kurs darueber,
    // und jedes Feld hier kostet elf Mal. 2 873 Byte waren es mit beiden, 2 235 sind es so.
    // `@id` wie auf der Kapitelseite selbst (`vorrendern.mjs`), sonst kennt der Graph jedes Kapitel
    // zweimal (27.11.2026, zweites SEO-Audit, S2).
    hasPart: kapitel.map((slug) => ({
      "@type": "LearningResource",
      "@id": `${herkunft + kapitelPfad(slug, buchIndex.pageSlugsList[0])}#kapitel`,
      name: buchIndex.pages[slug].title,
      url: herkunft + kapitelPfad(slug, buchIndex.pageSlugsList[0]),
    })),
  };
  // `</script>` in einem JSON-LD-Block beendet das Skript, egal wo es steht. Hier kann es nicht
  // vorkommen -- die Werte sind Kapiteltitel --, und genau darum steht der Riegel da: er kostet
  // nichts und faengt den Tag, an dem ein Aufgabentitel ein spitzes Klammerpaar traegt.
  const schemaText = JSON.stringify(schema).replace(/</g, "\\u003c");
  const schemaBlock = `<script type="application/ld+json">${schemaText}</script>`;

  // Das Vorrendern (Stufe 3, Punkt 4; `vorrendern.mjs` sagt, was und warum). Die Seiten des
  // Buchs liegen fertig als JSON in `src/book/seiten/`; gelesen werden sie hier, beim Bauen.
  // Die Huelle bekommt ihren Text ueber den Platzhalter `%VORAB%` und damit VOR dem Precache:
  // dessen Revision fuer `index.html` deckt also auch den Text. Die Kapitelseiten entstehen
  // danach aus der fertigen Huelle (`closeBundle` unten) und liegen ausserhalb des Precache --
  // `globPatterns` nennt nur `index.html` und `static/`, und der Dienstarbeiter holt sie aus dem
  // Netz zuerst.
  const erste = buchIndex.pageSlugsList[0];
  const seiten = Object.fromEntries(buchIndex.pageSlugsList.map((slug) => {
    const datei = path.resolve(hier, "src/book/seiten", `${slug}.json.load_by_url`);
    return [slug, {...JSON.parse(fs.readFileSync(datei, "utf8")), slug}];
  }));
  const vorabFuerHuelle = vorabHuelle(
    seiten[erste], kapitel.map((slug) => ({...seiten[slug], beschreibung: buchIndex.pages[slug].beschreibung})),
    erste);
  let ausgabe = null;

  const define = {
    // CRA setzte `PUBLIC_URL` aus `homepage`. Ohne Schraegstrich am Ende, denn der Quelltext
    // schreibt `${process.env.PUBLIC_URL}/pyodide/`.
    "process.env.PUBLIC_URL": JSON.stringify("/eidl"),
    "process.env.NODE_ENV": JSON.stringify(mode === "development" ? "development" : "production"),
    // Fuer die Kopfzeile unter dem Kapiteltitel (Buch.js), dieselbe wie im vorgerenderten HTML.
    "process.env.EIDL_AUTOR": JSON.stringify(kurs.anbieter),
    // Die Kennung der Rechenumgebung fuer den Service Worker (22.11.2026, Prüfung gegen Modern Web Guidance):
    // sha256 ueber Namen und Inhalt aller Dateien unter `public/pyodide/`, gekuerzt. Sie steht im
    // Namen des Caches, aus dem `/eidl/pyodide/*` kommt. Die Dateien behalten ihre Namen ueber
    // Fassungen hinweg (Abhängigkeitsabbau §E); ein neuer Inhalt gibt so einen neuen Cache, und
    // alte und neue Haelften einer Laufzeit koennen sich nicht mischen.
    "process.env.EIDL_PYODIDE_KENNUNG": JSON.stringify((() => {
      const ordner = path.resolve(hier, "public/pyodide");
      const h = crypto.createHash("sha256");
      for (const name of fs.readdirSync(ordner).sort()) {
        h.update(name + "\0");
        h.update(fs.readFileSync(path.join(ordner, name)));
      }
      return h.digest("hex").slice(0, 16);
    })()),
  };
  for (const name of DURCHGEREICHT) {
    // Nicht gesetzt wird zu `undefined` und damit falsch -- dieselbe Bedeutung wie bei CRA, nur
    // vollstaendiger: CRAs DefinePlugin ersetzte **nur gesetzte** Variablen und liess einen
    // unerreichbaren Zweig darum stehen (§N, der achte Firebase-Schluessel). Hier faellt er weg.
    define[`process.env.${name}`] =
      umgebung[name] === undefined ? "undefined" : JSON.stringify(umgebung[name]);
  }

  const aliasse = [
    // Dieselben Umleitungen wie in craco.config.js, mit denselben Begruendungen (§C, §O).
    {find: /^react-beautiful-dnd$/, replacement: path.resolve(hier, "src/dnd_aus.jsx")},
    {find: /^axios$/, replacement: path.resolve(hier, "src/axios_klein.js")},
    // Nur der nackte Name: `lodash/get` und Geschwister muessen weiter aufloesen, denn genau
    // daraus besteht der Ersatz.
    {find: /^lodash$/, replacement: path.resolve(hier, "src/lodash_klein.js")},
    // Die beiden letzten Sperren gegen React 19 (Stufe Q, 18.11.2026). Beide Pakete sind seit
    // 2022/2023 unberuehrt und erklaeren `react` bis einschliesslich 18; Ersatz sind zwei eigene
    // Komponenten, die nur koennen, was dieses Projekt benutzt. `react-toggle/style.css` faellt
    // damit auch weg -- das Aussehen steht in `css/main.scss` unter `.eidl-toggle`.
    {find: /^react-collapsible$/, replacement: path.resolve(hier, "src/collapsible_aus.jsx")},
    {find: /^react-toggle$/, replacement: path.resolve(hier, "src/toggle_aus.jsx")},
    {find: /^react-toggle\/style\.css$/, replacement: path.resolve(hier, "src/leer.css")},
    // Preact statt React (Verschlankung Stufe 3, Punkt 1, 19.11.2026; Integritaetssumme gegen die Registry verglichen). Der Quelltext bleibt, wie er ist:
    // nur die Aufloesung von `react`, `react-dom` und der JSX-Laufzeit zeigt auf `preact/compat`.
    // `react` und `react-dom` bleiben in `package.json`, weil Fremdpakete (`react-scroll`; bis zum
    // 22.11.2026 auch `reactjs-popup`) sie als Peer nennen und npm sie sonst von selbst nachinstallierte -- ins
    // Buendel kommen sie nicht mehr, das haelt `scripts/pruefe_budget.py` fest.
    {find: /^react$/, replacement: "preact/compat"},
    {find: /^react-dom$/, replacement: "preact/compat"},
    {find: /^react-dom\/client$/, replacement: "preact/compat/client"},
    {find: /^react\/jsx-runtime$/, replacement: "preact/compat/jsx-runtime"},
    {find: /^react\/jsx-dev-runtime$/, replacement: "preact/compat/jsx-dev-runtime"},
  ];
  if (!umgebung.REACT_APP_SENTRY_DSN) {
    aliasse.push({find: /^@sentry\/react$/, replacement: path.resolve(hier, "src/sentry_aus.jsx")});
  }
  if (umgebung.REACT_APP_DISABLE_FIREBASE) {
    aliasse.push(
      {find: /^firebase\/app$/, replacement: path.resolve(hier, "src/firebase_aus.js")},
      {find: /^firebase\/auth$/, replacement: path.resolve(hier, "src/firebase_aus.js")},
      {find: /^react-firebaseui\/StyledFirebaseAuth$/, replacement: path.resolve(hier, "src/firebaseui_aus.jsx")},
    );
  }

  return {
    base: "/eidl/",
    // Der Quelltext des Upstreams schreibt JSX in `.js`-Dateien. esbuild nimmt das von sich aus
    // nicht an; `include` schickt beide Endungen durch babel, wie CRA es tat.
    plugins: [
      {
        // Zwei Platzhalter in `index.html`, die nur der Build kennt (SEO-Durchgang 18.11.2026):
        // die Sprache (bis dahin stand dort fest `lang="en"`, waehrend die Oberflaeche deutsch
        // ist) und die Herkunft fuer `canonical` und die Open-Graph-Adressen. Die Herkunft kommt
        // aus `deploy/site.env`, damit sie an **einer** Stelle steht -- dieselbe Datei, aus der
        // `deploy/site_texte.py` Impressum und Startseite baut.
        name: "eidl-index-platzhalter",
        transformIndexHtml: (html) => html
          .replaceAll("%SPRACHE%", umgebung.REACT_APP_LANGUAGE || "de")
          .replaceAll("%HERKUNFT%", herkunft)
          .replaceAll("%KOPFTITEL%", html_(huelle.kopftitel))
          .replaceAll("%BESCHREIBUNG%", html_(huelle.beschreibung))
          .replaceAll("%SCHEMA%", schemaBlock)
          .replaceAll("%VORAB%", vorabFuerHuelle)
          // Die Kommentare in `index.html` sind fuer die, die den Quelltext lesen, nicht fuer jeden
          // Besucher: rund 2,8 KB auf der Huelle und auf jeder Kapitelseite (erstes SEO-Audit,
          // Befund 19, 23.11.2026). Stehen bleiben nur die Marken des Vorrenderns, die
          // `vorrendern.mjs` und `eidl/e2e/vorgerendert.js` suchen.
          .replace(/<!--(?!\/?eidl-vorab-->)[\s\S]*?-->\s*/g, ""),
      },
      {
        // Die zwoelf Kapitelseiten, aus der FERTIGEN Huelle -- mit den Skript- und Stilverweisen,
        // die Vite erst beim Bauen einsetzt. Jede bekommt ihren Kopf (Titel, Beschreibung,
        // Canonical, Open Graph, ein Schema, das auf den Kurs zeigt) und ihren Text. Findet
        // `kapitelSeite` eine der Stellen nicht genau einmal, bricht der Build ab.
        name: "eidl-kapitelseiten",
        apply: "build",
        configResolved: (c) => { ausgabe = path.resolve(c.root, c.build.outDir); },
        closeBundle() {
          const huelle = fs.readFileSync(path.join(ausgabe, "index.html"), "utf8");
          const liste = buchIndex.pageSlugsList;
          fs.rmSync(path.join(ausgabe, "kapitel"), {recursive: true, force: true});
          liste.forEach((slug, i) => {
            if (slug === erste) return;
            const seite = seiten[slug];
            const html = kapitelSeite(huelle, {
              seite,
              kopftitel: buchIndex.pages[slug].kopftitel,
              stand: buchIndex.pages[slug].stand,
              lizenz: kurs.lizenz,
              person,
              personName: kurs.anbieter,
              kursName: kurs.name,
              herkunft,
              beschreibung: buchIndex.pages[slug].beschreibung,
              adresse: herkunft + kapitelPfad(slug, erste),
              kurs: `${herkunft}/eidl/#kurs`,
              vorab: vorabKapitel(seite, {
                vorige: i > 0 ? seiten[liste[i - 1]] : null,
                naechste: i < liste.length - 1 ? seiten[liste[i + 1]] : null,
                erste,
                autor: kurs.anbieter,
              }),
            });
            const ziel = path.join(ausgabe, "kapitel", slug, "index.html");
            fs.mkdirSync(path.dirname(ziel), {recursive: true});
            fs.writeFileSync(ziel, html);
          });
        },
      },
      react({include: /\.[jt]sx?$/, exclude: [/\/node_modules\//]}),
      VitePWA({
        // Unser `src/service-worker.js` bleibt, wie er ist: er macht mehr als Zwischenspeichern
        // (`sync-message` fuer `input()` und den Stop-Knopf) und traegt die zweite Linie gegen die
        // Precache-Vergiftung (§SICHERHEIT_001). Das Plugin spielt hier nur die Rolle, die vorher
        // `workbox-webpack-plugin` in react-scripts hatte: die Dateiliste hineinschreiben.
        strategies: "injectManifest",
        srcDir: "src",
        filename: "service-worker.js",
        // Angemeldet wird der Worker von `src/serviceWorkerRegistration.js` (vom Upstream, und
        // er leitet nebenbei `/eidl` auf `/eidl/` um). Das Plugin soll nichts dazutun.
        injectRegister: null,
        // `public/manifest.json` gibt es schon; das Plugin soll keines erzeugen.
        manifest: false,
        devOptions: {enabled: false},
        injectManifest: {
          // Diese Liste haelt den Precache bei dem, was CRA hineinlegte: die gebauten Dateien
          // und die vier Kerndateien von Pyodide -- gemessen am Stand vom 17.11.2026, 11
          // Eintraege mit 10 522 615 Byte. Was aus `public/` kopiert wird, war nie drin
          // (bootstrap, die Symbole, `eidl_felder.json`, das numpy-Rad, `sqlite3.zip`), und das
          // bleibt so: eine groessere Liste waere eine Aenderung an der ersten Ladung und keine
          // Wartung.
          //
          // Seit dem 22.11.2026 OHNE die vier Pyodide-Dateien (Prüfung gegen Modern Web Guidance, Punkt 9).
          // Workbox holte sie beim ersten Besuch mit `cache: 'reload'` ein zweites Mal, rund 3,9 MB,
          // waehrend der Worker dieselben Dateien gerade lud -- und die `.wasm` und die Raeder kamen
          // ohnehin erst beim zweiten Besuch in einen Cache. Jetzt liegt die ganze Rechenumgebung in
          // EINEM Cache, dessen Name ihren Inhalt traegt (`service-worker.js`, Regel fuer
          // `/eidl/pyodide/`).
          globPatterns: [
            "index.html",
            "static/css/*.css",
            "static/js/*.js",
            "static/media/*",
          ],
          globIgnores: ["**/*.map", "**/*.LICENSE.txt"],
          // Was einen Inhaltshash im Namen traegt, braucht keine zweite Fassungskennung: workbox
          // haengt sonst `?__WB_REVISION__=…` an den Cache-Schluessel. webpack hatte das von
          // selbst getan (`revision: null` fuer gehashte Dateien), vite-plugin-pwa nicht -- und
          // daran ist am 18.11.2026 die Precache-Probe haengen geblieben: sie sucht den
          // Bundle-Eintrag mit `…\.js$`, und der Schluessel endete auf die Abfrage. Gemessen,
          // nicht vermutet: der Cache enthielt alle zwoelf Eintraege, nur unter anderen Namen.
          dontCacheBustURLsMatching: /^static\//,
          // Die Huelle unter ihrer Adresse `/eidl/`, nicht als `index.html` (22.11.2026). Der
          // Server leitet seit B46 (Server-Repo) `…/index.html` mit 308 auf das Verzeichnis um.
          // Workbox folgt der Umleitung und legt eine KOPIE der Antwort ab, und eine Kopie hat
          // `type: "default"` -- die verwirft `nurAusDemNetz` in `service-worker.js` als
          // moeglicherweise untergeschoben. Die Huelle kam danach nie mehr aus dem Precache,
          // offline also gar nicht. Gefunden von `eidl/e2e/precache.js` Punkt 7, live.
          manifestTransforms: [async (eintraege) => ({
            manifest: eintraege.map((e) => (e.url === "index.html" ? {...e, url: "./"} : e)),
            warnings: [],
          })],
          // CRAs Grenze war 5 MiB, und das `python_core.tar` liegt mit 5 242 880 Byte **genau**
          // darauf. Eine Zehnerblockgrenze mehr, und es waere still aus dem Precache gefallen.
          // Darum hier ausdruecklich mehr Luft -- und `scripts/pruefe_precache.py` zaehlt nach.
          maximumFileSizeToCacheInBytes: 8 * 1024 * 1024,
        },
      }),
    ],
    // JSX in `.js`-Dateien: der Upstream schreibt es so, und esbuild nimmt es bei dieser Endung
    // von sich aus nicht an (gemessen am 18.11.2026: auch `@vitejs/plugin-react` mit `include`
    // aendert daran nichts, der Fehler kommt vor dem Plugin aus dem Parser). Also hier, an der
    // Stelle, an der Vite seine esbuild-Umwandlung konfiguriert.
    esbuild: {
      loader: "jsx",
      include: /src\/.*\.[jt]sx?$/,
      exclude: [],
      // Die Lizenzhinweise der gebuendelten Pakete bleiben erhalten, und zwar **im Buendel**, am
      // Ende jeder Datei. webpack legte sie bis zum 17.11.2026 daneben
      // (`main.<hash>.js.LICENSE.txt`, 2 078 Byte); rollup kennt das nicht, und ein Plugin dafuer
      // waere eine neue Abhaengigkeit genau dort, wo wir gerade 1 054 losgeworden sind. Am Ende
      // der Datei zu stehen ist ausserdem die staerkere Lesart von „shall be included in all
      // copies": der Hinweis reist mit dem Code, nicht daneben. `scripts/erzeuge_lizenzen.py`
      // liest sie seitdem aus dem Buendel.
      legalComments: "eof",
    },
    optimizeDeps: {
      esbuildOptions: {loader: {".js": "jsx"}},
    },
    resolve: {alias: aliasse},
    define,
    // `import tarUrl from "./python_core.tar.load_by_url"` soll eine Adresse geben, keine Datei,
    // die jemand zu parsen versucht.
    assetsInclude: ["**/*.load_by_url"],
    worker: {
      // MODUL-WORKER, und die Begruendung hat sich am 19.11.2026 umgedreht. Bis dahin stand
      // hier `format: "iife"`, weil `pyodide.mjs` einen `importScripts`-Pfad trug, den es in
      // einem Modul-Worker nicht gibt. Pyodide 314 wirft beim Start schlicht
      // **"Classic web workers are not supported"** -- gemessen im Browser, nicht gelesen: die
      // Seite lud, der Editor stand da, der Run-Knopf auch, und nichts rechnete. Der Node-Test
      // `eidl/pyodide/test_core_tar.mjs` war dabei gruen (114/114), weil er Pyodide direkt laedt
      // und keinen Worker benutzt. Das ist die Lehre: ein Tor, das die Laufzeit anders startet
      // als das Produkt, prueft die Laufzeit und nicht das Produkt.
      format: "es",
      rollupOptions: {
        output: {
          // Eine Datei bleibt es trotzdem: `scripts/pruefe_budget.py` zaehlt vier Dateien
          // unter `static/js/`, und der Precache nennt sie einzeln. Ein Modul-Worker *koennte*
          // aufteilen; dass er es nicht tut, ist hier eine Entscheidung und kein Zufall.
          inlineDynamicImports: true,
          entryFileNames: "static/js/Worker.[hash].js",
          assetFileNames: "static/media/[name].[hash].[ext]",
        },
      },
    },
    build: {
      outDir: "eidl",
      // `.load_by_url` heisst, was es heisst: diese Mitbringsel kommen ueber eine Adresse und
      // nicht als `data:`-Zeichenkette im Buendel. Vites Vorgabe liegt bei 4 096 Byte, und das
      // war bis zum 18.11.2026 (Verschlankung Stufe 2) eine Schwelle ohne Entscheider: der neue
      // `buch_index.json.load_by_url` ist **3 831 Byte** und wurde damit stillschweigend als
      // base64 in `main.js` eingebacken -- mit einem Drittel Aufschlag, ohne eigenen
      // Inhaltshash, ohne Eintrag im Precache. Eine dreizehnte Buchseite haette ihn ueber die
      // Schwelle geschoben und das Verhalten umgelegt, ohne dass jemand etwas geaendert haette.
      // `false` heisst „immer eine Datei", `undefined` laesst die Vorgabe fuer alles andere
      // (die kleinen Bilder bleiben eingebacken, wie bisher).
      assetsInlineLimit: (pfad) => (pfad.endsWith(".load_by_url") ? false : undefined),
      // esbuild ist schneller, terser packt dichter -- und CRA hat terser benutzt. Gemessen am
      // 18.11.2026 am selben Quelltext: mit esbuild 323 108 Byte gzip, mit terser **306 870**.
      // Das sind 16 238 Byte, die jede Studierende beim ersten Besuch laedt; dafuer ist eine
      // Bauabhaengigkeit mehr zu haben. Zum Vergleich: unter CRA (das ebenfalls terser benutzte)
      // waren es 304 346 Byte, und die Differenz von 2 524 sind im Wesentlichen die
      // Lizenzhinweise, die jetzt **im** Buendel stehen statt in einer Datei daneben.
      minify: "terser",
      emptyOutDir: true,
      // Die Karten sind kein Luxus: `pruefe_firebase.py` sucht die Kennungen auch darin, und
      // `pruefe_buendel.py` liest die Aufstellung nach Paketen aus ihnen.
      sourcemap: true,
      // Dieselbe Aufteilung wie CRA, weil Pruefungen, Caddy-Regeln und Proben sie kennen.
      rollupOptions: {
        output: {
          entryFileNames: "static/js/main.[hash].js",
          chunkFileNames: "static/js/[name].[hash].js",
          assetFileNames: (info) => {
            const name = info.names?.[0] || info.name || "";
            if (name.endsWith(".css")) return "static/css/main.[hash].css";
            return "static/media/[name].[hash].[ext]";
          },
        },
      },
    },
    server: {
      // Ohne die beiden gibt es kein `SharedArrayBuffer`, und dann laufen `input()` und der
      // Stop-Knopf nicht. In der Auslieferung setzt sie Caddy (Rolle `code`).
      headers: {
        "Cross-Origin-Opener-Policy": "same-origin",
        "Cross-Origin-Embedder-Policy": "require-corp",
      },
    },
  };
});
