// Titel, Beschreibung und kanonische Adresse der angezeigten Seite.
//
// WARUM ES DAS GIBT (SEO-Durchgang 19.11.2026, Befund 1). Die zwölf Kapitel lagen unter **einer**
// indexierbaren Adresse. Gemessen am ausgelieferten Stand:
//
//   * `/eidl/?page=EiDL_6_Training_Optimierer` liefert nach dem Rendern **13 482 Zeichen** Text
//     und ein richtiges `<h1>Training und Optimierer</h1>` -- die Adresse ist also längst da und
//     für einen Crawler eine eigene (eine Abfrage ist Teil der Adresse, ein `#fragment` nicht).
//   * Aber `<title>`, `<meta name="description">` und `<link rel="canonical">` waren auf allen
//     zwölf **identisch**, und das Canonical zeigte auf die Hülle `/eidl/`. Das ist die Ansage
//     „nimm diese Adresse nicht, nimm die Hülle" -- zwölf Kapitel werden zu einer Seite mit
//     937 Zeichen.
//
// Hier wird das Gegenteil gesagt: jedes Kapitel nennt seinen Titel, seine Beschreibung und sich
// selbst als kanonische Adresse. Mehr kann eine App, die im Browser läuft, nicht tun; die
// vollständige Antwort wäre das Vorrendern des Aufgabentexts (Stufe 3, Punkt 4 der
// Verschlankung). Was hier **nicht** behoben ist und auch nicht behoben werden kann:
// wer kein JavaScript ausführt -- und das sind die meisten KI-Crawler -- sieht weiter den
// gebauten Kopf der Hülle. Das ist der sichere Fehlerfall (eine Seite statt zwölf), nicht ein
// falscher.
//
// DIE GRUNDADRESSE KOMMT AUS DEM GEBAUTEN DOKUMENT und nicht aus `window.location`: im
// `<link rel="canonical">` der Hülle steht die Herkunft aus `deploy/site.env`, durch
// `vite.config.js` eingesetzt. Eine Kopie derselben Seite unter einer anderen Adresse (ein
// Testserver, ein Spiegel) soll also weiter auf das Original zeigen und nicht auf sich selbst --
// genau dafür ist ein Canonical da. `eidl/e2e/indexierbar.js` liest dieselbe Grundadresse und
// prüft deshalb auch lokal das Richtige.

const element = (selektor, bauen) => {
  let el = document.head.querySelector(selektor);
  if (!el) {
    el = bauen();
    document.head.append(el);
  }
  return el;
};

// Die Grundadresse wird **einmal** gelesen, bevor irgendetwas sie überschreibt.
//
// Seit dem Vorrendern (19.11.2026) traegt eine KAPITELSEITE ihr eigenes Canonical
// (`…/eidl/kapitel/<slug>/`). Die Grundadresse ist darum alles bis einschliesslich `/eidl/` --
// vorher genuegte es, Abfrage und Anker abzuschneiden, und das ergaebe hier den Pfad des
// Kapitels als Grund und fuer jedes weitere Kapitel `…/kapitel/A/kapitel/B/`.
const grund = (() => {
  const gebaut = document.head.querySelector('link[rel="canonical"]')?.getAttribute("href");
  const bis = gebaut?.match(/^.*?\/eidl\//);
  if (bis) {
    return bis[0];
  }
  // Ohne gebautes Canonical (sollte nicht vorkommen -- `frontend/index.html` trägt es) bleibt
  // die eigene Herkunft. Lieber eine Adresse, die stimmt, als keine.
  return `${window.location.origin}/eidl/`;
})();

export const grundadresse = () => grund;

const SUFFIX = "EiDL interaktiv";

export const setzeKopf = ({titel, beschreibung, abfrage}) => {
  if (titel) {
    document.title = titel.includes(SUFFIX) ? titel : `${titel} – ${SUFFIX}`;
  }
  if (beschreibung) {
    element('meta[name="description"]', () => {
      const m = document.createElement("meta");
      m.setAttribute("name", "description");
      return m;
    }).setAttribute("content", beschreibung);
  }
  // `abfrage` ist der Teil nach der Grundadresse, also `""` für die Hülle selbst und
  // `kapitel/<slug>/` für jedes weitere Kapitel (bis zum 19.11.2026: `?page=<slug>`). Nie das `#fragment`: für eine Suchmaschine ist es
  // kein Teil der Adresse, und ein Canonical mit Fragment wäre eine Adresse, die niemand meint.
  element('link[rel="canonical"]', () => {
    const l = document.createElement("link");
    l.setAttribute("rel", "canonical");
    return l;
  }).setAttribute("href", grund + (abfrage || ""));
  // Open Graph zeigt auf dasselbe. Ohne diese Zeile stünde in einem geteilten Link die Hülle,
  // und der Empfänger landete auf „Willkommen" statt auf dem Kapitel.
  const og = document.head.querySelector('meta[property="og:url"]');
  if (og) og.setAttribute("content", grund + (abfrage || ""));
  const ogt = document.head.querySelector('meta[property="og:title"]');
  if (ogt && titel) ogt.setAttribute("content", titel.includes(SUFFIX) ? titel : `${titel} – ${SUFFIX}`);
};
