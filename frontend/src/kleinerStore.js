// Der Zustand der App, ohne Redux (Verschlankung Stufe 3, Punkt 3).
//
// Bis zum 19.11.2026 standen hier vier Pakete: `redux`, `react-redux`, `redux-thunk` und davor
// `redux-logger`. Gebraucht wurde davon, nachgezaehlt:
//
//   * EIN Store mit EINEM Zweig (`book`) -- `combineReducers` fuer genau einen Schluessel;
//   * `dispatch` mit gewoehnlichen Aktionen. `makeThunk` in `frontendlib/redact.js` hat niemand
//     aufgerufen, also auch `redux-thunk` nicht; es wird hier trotzdem verstanden (eine Funktion
//     als Aktion bekommt `dispatch` und `getState`), damit der naechste, der es benutzt, nicht
//     still eine verschluckte Aktion bekommt;
//   * eine Middleware, die nach jeder Aktion in `localforage` speichert;
//   * `connect` an zwei Stellen (`App.js` und das unbenutzte `TextContainer`), `Provider` an einer;
//   * `window.reduxStore` mit `getState` und `dispatch` -- `eidl/e2e/ui_befunde.js` schickt darueber
//     eine Aktion in die laufende Seite, `tests/test_frontend.py` liest den Zustand aus.
//
// Was wegfaellt, mit Absicht: die Anbindung an die Redux-Entwicklerwerkzeuge des Browsers und
// der Redux-Verstaerker von Sentry. Sentry ist in dieser Auslieferung aus (`pruefe_sentry.py`
// haelt das fest); wer es einschaltet, bekommt Fehlerberichte weiter, nur ohne die Liste der
// letzten Aktionen.
//
// `connect` liest den Zustand ueber `useSyncExternalStore`. Das kennt React seit 18 und
// `preact/compat` ebenso -- der Ersatz haengt also nicht an React, und das ist der Grund, warum
// er vor Punkt 1 (Preact) kommt. Der Schnappschuss ist der GANZE Zustand: er bleibt dieselbe
// Referenz, bis eine Aktion ihn aendert. Wer stattdessen das Ergebnis der Auswahlfunktion als
// Schnappschuss nimmt, bekommt bei jedem Aufruf ein neues Objekt und eine Endlosschleife.
import React from "react";

export function erzeugeStore(reducer, {nachJederAktion} = {}) {
  let zustand = reducer(undefined, {type: "@@eidl/INIT"});
  const hoerer = new Set();
  const store = {
    getState: () => zustand,
    dispatch(aktion) {
      if (typeof aktion === "function") {
        return aktion(store.dispatch, store.getState);
      }
      zustand = reducer(zustand, aktion);
      // Kopie der Menge: ein Hoerer, der sich beim Benachrichtigen abmeldet, soll die Schleife
      // nicht durcheinanderbringen.
      [...hoerer].forEach((h) => h());
      if (nachJederAktion) {
        nachJederAktion(store, aktion);
      }
      return aktion;
    },
    subscribe(h) {
      hoerer.add(h);
      return () => hoerer.delete(h);
    },
  };
  return store;
}

// `combineReducers` fuer die Faelle, die hier vorkommen: gibt jeder Zweig seinen alten Zustand
// zurueck, bleibt auch das Ganze dieselbe Referenz -- sonst malte jede Aktion, die nichts aendert,
// die ganze App neu.
export const verbinde = (zweige) => (zustand = {}, aktion) => {
  let neu = zustand;
  for (const [name, reducer] of Object.entries(zweige)) {
    const teil = reducer(zustand[name], aktion);
    if (teil !== zustand[name]) {
      if (neu === zustand) neu = {...zustand};
      neu[name] = teil;
    }
  }
  return neu;
};

let derStore = null;
export const setzeStore = (s) => { derStore = s; };

export const connect = (auswahl) => (Komponente) => {
  function Verbunden(props) {
    const zustand = React.useSyncExternalStore(derStore.subscribe, derStore.getState);
    return <Komponente {...props} {...auswahl(zustand)}/>;
  }
  Verbunden.displayName = `Verbunden(${Komponente.displayName || Komponente.name || "Komponente"})`;
  return Verbunden;
};
