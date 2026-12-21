// Der vorgerenderte Text, abgegriffen, BEVOR React `#root` leert.
//
// `index.html` traegt im Wurzelelement den fertigen Kapiteltext (`frontend/vorrendern.mjs`).
// `createRoot(...).render()` ersetzt ihn sofort -- erst durch die Suspense-Ersatzanzeige, dann
// durch den Buchrahmen, der so lange „Wird geladen ..." zeigt, bis die Kapiteldatei da ist. Ohne
// dieses Modul stuende also: Text, dann kein Text, dann wieder Text. Mit ihm malen beide
// Wartezustaende denselben Text an dieselbe Stelle (`App.js`, `Buch.js`), und weil React dabei
// ersetzt und nicht verschiebt, springt nichts (Messung: `eidl/e2e/vorgerendert.js`).
//
// Dieses Modul wird von `App.js` geladen, also beim Start, bevor `index.js` rendert. Der
// nachgeladene Buchteil importiert es auch und bekommt denselben, schon gelesenen Wert.
//
// Nicht benutzt wird der Text
//   * auf der Huelle: dort ist er nur fuer Leser ohne JavaScript da (`eidl-vorab-nur-ohne-js`),
//     denn wer wiederkommt, landet auf seinem gemerkten Kapitel und nicht auf „Willkommen";
//   * wenn ein Anker ein ANDERES Kapitel nennt als die Seite (`/eidl/kapitel/A/#B`): der Anker
//     gewinnt, und der Text von A waere der falsche.

const lies = () => {
  const el = document.querySelector("#root > .eidl-vorab");
  if (!el || el.classList.contains("eidl-vorab-nur-ohne-js")) return null;
  const slug = el.dataset.seite;
  const anker = window.location.hash.substring(1);
  if (anker && anker !== slug && !["ide", "question"].includes(anker)) return null;
  const text = el.querySelector(".book-text");
  return text ? {slug, html: text.outerHTML} : null;
};

export const vorab = typeof document === "undefined" ? null : lies();

// Gilt der Text fuer das Kapitel, das gerade verlangt ist? Beim Kapitelwechsel zeigt
// `currentPage()` ebenfalls den Platzhalter, solange die neue Datei laedt -- dann waere der
// alte Text der falsche.
export const vorabFuer = (pageSlug) =>
  vorab && (pageSlug === "loading_placeholder" || pageSlug === vorab.slug) ? vorab : null;
