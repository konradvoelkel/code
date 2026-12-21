// Seit dem 19.11.2026 ohne Redux: `kleinerStore.js` traegt, was davon gebraucht wurde, und sagt,
// was mit Absicht wegfiel (Verschlankung Stufe 3, Punkt 3). `redux-logger` war schon am 18.11.
// gegangen -- es schrieb jede Aktion samt Aufgabentext und Code in die Konsole jeder Studierenden.
import {connect, erzeugeStore, setzeStore, verbinde} from "./kleinerStore";
import {dispatcher, redact, TextContainer} from "./frontendlib";
import {bookReducer, localStore, navigate} from "./book/store";
import * as Sentry from "@sentry/react";

const sentryDsn = process.env.REACT_APP_SENTRY_DSN;
if (sentryDsn) {
  console.log('Configuring sentry');
  Sentry.init({
    dsn: sentryDsn,
    normalizeDepth: 5,
    beforeBreadcrumb(breadcrumb, hint) {
      const {message} = breadcrumb;
      // Exclude console logging of redux actions
      if (message.includes("prev state") || message.includes("next state") || message.includes("%c action  ")) {
        return null;
      }
      return breadcrumb;
    },
  });
}

const {delegateReducer} = redact("root");

TextContainer.connect = connect;

// Nach jeder Aktion speichern, wie vorher die Middleware: erst ist der Zustand aktualisiert, dann
// wird er geschrieben -- in derselben Form wie bei Firebase.
const speichern = (store) => {
  const {user, editorContent} = store.getState().book;
  if (!user.uid) {  // still in initial loading stage
    return;
  }
  localStore.setItem('user', {editorContent, ...user});
};

const reducer = delegateReducer(
  verbinde({
    book: bookReducer,
  })
);

export const store = erzeugeStore(reducer, {nachJederAktion: speichern});
setzeStore(store);

dispatcher.store = store;
redact.store = store;
// ABSICHT, kein Rest: `eidl/e2e/ui_befunde.js` schickt darueber Aktionen in die laufende Seite
// und `tests/test_frontend.py` liest den Zustand aus. Ohne diese Zeile messen beide nichts.
window.reduxStore = store;

navigate();
