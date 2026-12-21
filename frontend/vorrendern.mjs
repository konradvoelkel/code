// Vorrendern des Aufgabentexts (Verschlankung Stufe 3, Punkt 4).
//
// WAS DAS IST. Der Aufgabentext steht beim Bauen fest: jede Seite des Buchs liegt als JSON mit
// fertigem HTML je Schritt in `src/book/seiten/`. Bis zum 19.11.2026 kam er trotzdem erst nach
// dem JavaScript auf die Seite -- wer keins ausfuehrt (die meisten KI-Crawler, viele
// Textextraktoren), sah von zwoelf Kapiteln die Huelle mit 937 Zeichen. Hier wird derselbe Text
// beim Bauen in statisches HTML geschrieben, und zwar in DIESELBE DOM-Form, die die App malt
// (`.book-container > main.book-text.markdown-body > div > h1, div#step-text-N`; `<main>` seit dem
// 22.11.2026, Prüfung gegen Modern Web Guidance). Darum kann React
// ihn spaeter ersetzen, ohne dass etwas springt: was ersetzt wird, ist neu, nicht verschoben.
//
// ZWEI ARTEN VORAB, und der Unterschied ist der Kern des Entwurfs:
//
//   * Eine KAPITELSEITE (`/eidl/kapitel/<slug>/`) nennt ihr Kapitel in der Adresse, und die
//     Adresse gewinnt gegen das Gemerkte (`book/store.js`). Der vorgerenderte Text ist dort also
//     der richtige, er bleibt sichtbar, bis die App dasselbe malt.
//   * Die HUELLE (`/eidl/`) nennt nichts. Wer wiederkommt, landet dort auf SEINEM gemerkten
//     Kapitel. Ein sichtbar vorgerenderter Willkommenstext blitzte bei jedem dieser Besuche auf
//     und wuerde dann ersetzt. Darum traegt die Huelle ihren Text samt Liste aller Kapitel nur
//     fuer Leser OHNE JavaScript (`eidl-vorab-nur-ohne-js`); mit JavaScript sieht sie aus wie
//     vorher.
//
// OHNE JAVASCRIPT IST DAS GANZE KAPITEL SICHTBAR, mit JavaScript bleibt es Schritt fuer Schritt.
// Die spaeteren Schritte tragen `eidl-vorab-spaeter`; das Stylesheet verbirgt sie, ein
// `<noscript><style>` in `index.html` zeigt sie. Ohne JavaScript laeuft der Editor ohnehin nicht,
// also ist der ganze Text das Nuetzlichste, was die Seite dann bieten kann -- und mit
// JavaScript ist vom ersten Malen an nur Schritt 1 zu sehen, ohne Aufblitzen. Ein Inline-Skript
// ginge nicht: die CSP erlaubt keins, Inline-Styles schon.

import {readFileSync} from "node:fs";

const SUFFIX = "EiDL interaktiv";

// Die Fusszeile im ausgelieferten HTML (27.11.2026, zweites SEO-Audit, Befund M1): Bis dahin
// entstand sie nur per JavaScript (`Fusszeile.js`), und ohne JavaScript erreichte man Impressum,
// Datenschutz und Ueber auf zwoelf von sechzehn Seiten nicht -- auch kein Crawler, der kein
// JavaScript ausfuehrt. Die Liste ist dieselbe wie in `Fusszeile.js` und `deploy/site_texte.py`.
const NAVIGATION = JSON.parse(readFileSync(new URL("./src/navigation.json", import.meta.url), "utf8"));
const fussOhneJs = (klasse = "") =>
  `<nav class="eidl-fuss${klasse}" aria-label="Weitere Seiten"><ul>`
  + NAVIGATION.seiten.filter((s) => s.fuss)
    .map((s) => `<li><a href="${attr(s.pfad)}">${textEsc(s.fuss)}</a></li>`).join("")
  + (NAVIGATION.skript ? `<li><a href="${attr(NAVIGATION.skript)}">Skript</a></li>` : "")
  + `</ul></nav>`;

export const ohneMarkup = (html) =>
  html.replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();

export const attr = (text) =>
  text.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

const textEsc = (text) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

// Die Adresse eines Kapitels kommt aus `src/kapiteladresse.js` -- derselben Datei, mit der der
// Browser sie liest und schreibt. Die erste Seite IST die Huelle; zwei Adressen fuer denselben
// Inhalt waeren genau der Fehler, den der SEO-Durchgang an der Sitemap behoben hat. Ein zweites
// Mal steht die Form nur in `deploy/site_texte.py` (Python), und `eidl/e2e/vorgerendert.js`
// haelt beide aneinander.
import {kapitelPfad} from "./src/kapiteladresse.js";
export {kapitelPfad};

// Die Auflösung (seit dem 27.11.2026) steht fuer Leser ohne JavaScript zugeklappt unter der
// Aufgabe. Mit JavaScript bleibt sie verborgen (`eidl-vorab-spaeter`), bis die Aufgabe bestanden
// ist; dann malt die App sie selbst (`PassedStep` in `Buch.js`).
const aufloesung = (s) => s.aufloesung
  ? `<details class="aufloesung eidl-vorab-spaeter"><summary>Auflösung</summary>${s.aufloesung}</details>`
  : "";

// Das Geruest aus dem Editor, ohne Loesung (27.11.2026, SEO_002 Nr. 3): 25 Fragen
// sprechen von Code „im Editor“, und ohne JavaScript war er nirgends zu sehen. Nur ohne JavaScript
// sichtbar (`eidl-vorab-nur-ohne-js`): mit JavaScript steht er im Editor, und ein Block, der beim
// Hydrieren verschwindet, waere ein Layoutsprung. Die Klasse versteckt ihn per Stylesheet, also
// sehen Textextraktoren ohne CSS ihn trotzdem.
const geruest = (s) => s.vorlage
  ? `<div class="eidl-vorab-nur-ohne-js"><p><em>Im Editor steht dazu:</em></p>`
    + `<pre><code class="language-python">${textEsc(s.vorlage)}</code></pre></div>`
  : "";

const schritt = (s, i, spaeter) =>
  `<div id="step-text-${i}"${i > 0 ? ` class="pt-3${spaeter ? " eidl-vorab-spaeter" : ""}"` : ""}>`
  + `<div>${s.text}</div>${geruest(s)}${aufloesung(s)}<hr style="margin:0"></div>`;

// Was nur ohne JavaScript zu sehen ist: Wege weiter, und der Satz, warum hier nichts laeuft.
const weiterOhneJs = (links) =>
  `<nav class="eidl-vorab-spaeter eidl-vorab-weiter" aria-label="Kapitel">`
  + `<p><em>Zum Ausführen des Codes braucht diese Seite JavaScript. Der Text steht auch ohne da.</em></p>`
  + `<ul>${links.map(([href, text]) => `<li><a href="${attr(href)}">${textEsc(text)}</a></li>`).join("")}</ul>`
  + `</nav>`;

// Wer das Kapitel geschrieben hat und wozu es gehoert, im ausgelieferten HTML (27.11.2026, zweites
// SEO-Audit; offen seit Befund 9 des ersten): Ohne JavaScript nannte keine Kapitelseite Vorlesung,
// Umfang oder Autor. Seit dem dritten Audit (selber Tag) auch mit JavaScript sichtbar: `Buch.js`
// (`Kopfzeile`) malt nach dem Hydrieren dieselbe Zeile mit derselben Klasse, also ohne Sprung.
const kopfzeile = (seite, autor) => {
  const n = seite.steps.filter((s) => s.text.includes('class="aufgabe-titel"')).length;
  return `<p class="eidl-kopf">${n} Aufgaben zur Vorlesung `
    + `<em>Einführung in Deep Learning</em>${autor ? ` von <a href="/ueber/#autor">${textEsc(autor)}</a>` : ""},`
    + ` kostenlos und ohne Konto.</p>`;
};

export function vorabKapitel(seite, {vorige, naechste, erste, autor}) {
  const links = [];
  if (vorige) links.push([kapitelPfad(vorige.slug, erste), `← ${ohneMarkup(vorige.title)}`]);
  links.push(["/eidl/", "Alle Kapitel"]);
  if (naechste) links.push([kapitelPfad(naechste.slug, erste), `${ohneMarkup(naechste.title)} →`]);
  return `<div class="book-container eidl-vorab" data-seite="${attr(seite.slug)}">`
    + `<main class="book-text markdown-body"><div>`
    + `<h1>${seite.title}</h1>`
    + kopfzeile(seite, autor)
    + seite.steps.map((s, i) => schritt(s, i, true)).join("")
    + weiterOhneJs(links)
    + fussOhneJs(" eidl-vorab-spaeter")
    + `</div></main></div>`;
}

export function vorabHuelle(willkommen, kapitel, erste) {
  const liste = kapitel.map((k) =>
    `<li><a href="${attr(kapitelPfad(k.slug, erste))}">${textEsc(ohneMarkup(k.title))}</a>`
    + (k.beschreibung ? ` – ${textEsc(k.beschreibung)}` : "") + `</li>`).join("");
  return `<div class="book-container eidl-vorab eidl-vorab-nur-ohne-js" data-seite="${attr(willkommen.slug)}">`
    + `<main class="book-text markdown-body"><div>`
    + `<h1>${willkommen.title}</h1>`
    + willkommen.steps.map((s) => `<div>${s.text}</div>`).join("")
    + `<h2>Kapitel</h2><ol>${liste}</ol>`
    + `<p><em>Zum Ausführen des Codes braucht diese Seite JavaScript. Lesen können Sie die Kapitel auch ohne.</em></p>`
    + fussOhneJs()
    + `</div></main></div>`;
}

// Ersetzt genau EINE Stelle und bricht sonst ab. Die Kapitelseiten entstehen aus der gebauten
// Huelle; findet ein Muster nichts oder zweimal etwas, hat sich `index.html` geaendert, und eine
// Seite mit dem Kopf der Huelle waere genau der Fehler, den das hier beheben soll.
const einmal = (html, muster, ersatz, was) => {
  const treffer = html.match(new RegExp(muster.source, "g")) || [];
  if (treffer.length !== 1) {
    throw new Error(`vorrendern: ${was} -- ${treffer.length} Treffer statt 1 in der gebauten index.html.`);
  }
  return html.replace(muster, () => ersatz);
};

export function kapitelSeite(huelle, {seite, kopftitel, stand, lizenz, person, personName, kursName, herkunft, beschreibung, adresse, kurs, vorab}) {
  // `kopftitel` aus dem Buchindex, etwa „Tensoren: 16 PyTorch-Aufgaben" (23.11.2026,
  // erstes SEO-Audit, Befund 12). Die App setzt denselben, sobald sie laeuft (`book/store.js`).
  const titel = `${ohneMarkup(kopftitel || seite.title)} – ${SUFFIX}`;
  const schema = {
    "@context": "https://schema.org",
    "@type": "LearningResource",
    "@id": `${adresse}#kapitel`,
    name: ohneMarkup(seite.title),
    description: beschreibung,
    url: adresse,
    inLanguage: "de",
    learningResourceType: "Übungsaufgaben",
    isAccessibleForFree: true,
    // Mit Typ, Namen und Adresse und nicht nur der Kennung (27.11.2026, zweites SEO-Audit, S1):
    // Eine Suchmaschine liest die einzelne Seite und sieht Kurs und Urheber sonst nicht.
    isPartOf: {"@type": "Course", "@id": kurs, ...(kursName ? {name: kursName} : {}),
      ...(herkunft ? {url: `${herkunft}/eidl/`} : {})},
    // Seit dem 23.11.2026 (erstes SEO-Audit, Befunde 11 und 14): Lizenz, Urheber und Stand am
    // Kapitel selbst, nicht nur am Kurs -- ein Kapitel wird einzeln gefunden und einzeln zitiert.
    ...(lizenz ? {license: lizenz} : {}),
    ...(person ? {creator: {"@type": "Person", "@id": person, ...(personName ? {name: personName} : {}),
      ...(herkunft ? {url: `${herkunft}/ueber/`} : {})}} : {}),
    ...(stand ? {dateModified: stand} : {}),
  };
  // Der Weg dorthin: Start, Uebungen, Kapitel. Die Namen stehen so in der Fusszeile und im
  // Kopf der Kursseite.
  const pfad = herkunft ? {
    "@type": "BreadcrumbList",
    itemListElement: [
      {"@type": "ListItem", position: 1, name: "Start", item: `${herkunft}/`},
      {"@type": "ListItem", position: 2, name: "Übungen", item: `${herkunft}/eidl/`},
      {"@type": "ListItem", position: 3, name: ohneMarkup(seite.title), item: adresse},
    ],
  } : null;
  const ld = pfad
    ? {"@context": "https://schema.org", "@graph": [{...schema, "@context": undefined}, pfad]}
    : schema;
  let html = huelle;
  html = einmal(html, /<title>[\s\S]*?<\/title>/, `<title>${textEsc(titel)}</title>`, "<title>");
  html = einmal(html, /<meta name="description" content="[^"]*"\s*\/?>/,
    `<meta name="description" content="${attr(beschreibung)}"/>`, "description");
  html = einmal(html, /<link rel="canonical" href="[^"]*"\s*\/?>/,
    `<link rel="canonical" href="${attr(adresse)}"/>`, "canonical");
  html = einmal(html, /<meta property="og:url" content="[^"]*"\s*\/?>/,
    `<meta property="og:url" content="${attr(adresse)}"/>`, "og:url");
  html = einmal(html, /<meta property="og:title" content="[^"]*"\s*\/?>/,
    `<meta property="og:title" content="${attr(titel)}"/>`, "og:title");
  html = einmal(html, /<meta property="og:description" content="[^"]*"\s*\/?>/,
    `<meta property="og:description" content="${attr(beschreibung)}"/>`, "og:description");
  html = einmal(html, /<script type="application\/ld\+json">[\s\S]*?<\/script>/,
    `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>`,
    "JSON-LD");
  html = einmal(html, /<!--eidl-vorab-->[\s\S]*?<!--\/eidl-vorab-->/,
    `<!--eidl-vorab-->${vorab}<!--/eidl-vorab-->`, "Vorab-Bereich");
  return html;
}
