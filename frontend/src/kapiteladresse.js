// Welche Adresse ein Kapitel hat, und welches Kapitel eine Adresse nennt.
//
// Seit dem Vorrendern (Verschlankung Stufe 3, Punkt 4, 19.11.2026) hat jedes Kapitel ausser dem
// ersten einen eigenen PFAD: `/eidl/kapitel/<slug>/`. Dort liegt eine statische Seite mit dem
// fertigen Text, und genau sie ist die kanonische Adresse. Vorher war es `/eidl/?page=<slug>` --
// eine Abfrage, und einer Abfrage kann ein statischer Server keine eigene Datei geben (Caddy
// liefert unter `/eidl/*` jede vorhandene Datei und sonst die Huelle).
//
// Die alten Formen gelten weiter, als Wege hinein: `?page=<slug>` (geteilte Links von gestern)
// und `#<slug>` (das Inhaltsverzeichnis arbeitet mit Ankern, damit ein Klick darin keine neue
// Seite laedt und Pyodide nicht neu startet). Die App schreibt die Adresse danach auf den Pfad
// um, ohne neu zu laden (`book/store.js`).
//
// Dieselbe Form steht in `frontend/vorrendern.mjs` (Bauen) und `deploy/site_texte.py` (Sitemap,
// llms.txt). `eidl/e2e/vorgerendert.js` haelt die drei aneinander.

const PRAEFIX = "/eidl/kapitel/";

export const kapitelPfad = (slug, erste) =>
  slug === erste ? "/eidl/" : `${PRAEFIX}${encodeURIComponent(slug)}/`;

// Das Kapitel, das der PFAD nennt, oder null.
export const slugAusPfad = (pfad = window.location.pathname) => {
  if (!pfad.startsWith(PRAEFIX)) return null;
  const rest = pfad.slice(PRAEFIX.length).replace(/\/.*$/, "");
  try {
    return rest ? decodeURIComponent(rest) : null;
  } catch (e) {
    return null;
  }
};

// Was die Adresse nennt, in der Reihenfolge, die `loadUserAndPages` seit dem 19.11.2026 gilt:
// der Anker (den die App selbst setzt oder das Inhaltsverzeichnis), dann der Pfad, dann die alte
// Abfrage. Ob der Name ein Kapitel ist, entscheidet der Aufrufer -- er kennt die Liste.
//
// Ein Anker `#aufgabe-…` nennt keine Seite, sondern eine Aufgabe auf ihr (die Ueberschriften im
// Aufgabentext, seit dem 23.11.2026, core/eidl_steps.py). Er wird hier uebergangen, sonst hielte
// die App ihn fuer einen Kapitelnamen und suchte eine Seite, die es nicht gibt.
export const istAufgabenanker = (anker) => anker.startsWith("aufgabe-");

export const genannteSeite = (sonderanker = () => false) => {
  const anker = window.location.hash.substring(1);
  if (anker && !sonderanker(anker) && !istAufgabenanker(anker)) return anker;
  return slugAusPfad() || new URLSearchParams(window.location.search).get("page");
};
