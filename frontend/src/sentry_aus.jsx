// Ersatz fuer @sentry/react in einem Build ohne REACT_APP_SENTRY_DSN (EiDL, 16.11.2026).
//
// Warum: ohne DSN tut Sentry nichts -- `Sentry.init` wird in `store.js` nur unter `if (sentryDsn)`
// aufgerufen, und `FeedbackMenuButton` gibt ohne DSN `null` zurueck (`Feedback.js:120`). Im Bundle
// lag es trotzdem: 57 Module, 308 kB Quelltext, gemessen an der Source Map des ausgelieferten
// Bundles. Ein `import()` haette daran nichts geaendert, weil `import * as Sentry` in fuenf Dateien
// im Modulkopf steht. Darum leitet `craco.config.js` den Namen `@sentry/react` auf diese Datei um,
// solange kein DSN gesetzt ist -- die fuenf Dateien bleiben unveraendert, die Divergenz zum
// Upstream ist eine Zeile im Build und nicht in seinem Quelltext.
//
// Was hier stehen muss: genau die Namen, die der Quelltext benutzt. Fehlt einer, bricht die Seite
// erst zur Laufzeit ab, und zwar an der unangenehmsten Stelle (Fehlerbehandlung). Dagegen prueft
// `scripts/pruefe_sentry.py` bei jedem Build, dass jedes benutzte `Sentry.<name>` hier exportiert
// ist -- so seit Stufe C des Abhängigkeitsabbaus.
//
// Die einzige Stelle, die wirklich etwas tut, ist `ErrorBoundary`: sie faengt Fehler beim Rendern
// und zeigt die Fehlerseite statt einer weissen Seite. Das ist React, nicht Sentry -- Sentry hat
// dort nur zusaetzlich gemeldet. Geprueft wird es im Browser (eidl/e2e/ui_befunde.js: ein
// erzwungener Fehler im Zustand muss die Fehlerseite bringen).
import React from "react";

export function init() {}

export function captureException(fehler) {
  console.error("[EiDL] Fehler (nicht gemeldet, kein Sentry):", fehler);
}

export function captureEvent() {}

export function captureMessage(nachricht) {
  console.log("[EiDL] Meldung (nicht gemeldet, kein Sentry):", nachricht);
}

export function setUser() {}

export function setExtra() {}

export function setTag() {}

export function setContext() {}

export function lastEventId() {
  return undefined;
}

// Ein Bereich ("scope"), der alles annimmt und nichts tut. `Feedback.js` ruft darauf
// `setFingerprint`; die uebrigen stehen da, damit eine spaetere Zeile aus dem Upstream nicht an
// einem fehlenden Namen abbricht.
const leererBereich = {
  setFingerprint() {},
  setExtra() {},
  setExtras() {},
  setTag() {},
  setTags() {},
  setLevel() {},
  setUser() {},
  setContext() {},
  addEventProcessor() {},
  clear() {},
};

export function withScope(funktion) {
  return funktion(leererBereich);
}

export function configureScope(funktion) {
  return funktion(leererBereich);
}

// Ein Redux-Enhancer, der den Store unveraendert durchlaesst.
export const createReduxEnhancer = () => (erzeugeStore) => (...argumente) => erzeugeStore(...argumente);

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = {fehler: null};
    this.zuruecksetzen = this.zuruecksetzen.bind(this);
  }

  static getDerivedStateFromError(fehler) {
    return {fehler};
  }

  componentDidCatch(fehler, info) {
    console.error("[EiDL] Fehler in der Oberflaeche:", fehler, info && info.componentStack);
  }

  zuruecksetzen() {
    this.setState({fehler: null});
  }

  render() {
    const {fehler} = this.state;
    if (!fehler) {
      return <>{this.props.children}</>;
    }
    const {fallback} = this.props;
    if (typeof fallback === "function") {
      return fallback({
        error: fehler,
        componentStack: null,
        eventId: null,
        resetError: this.zuruecksetzen,
      });
    }
    return fallback === undefined ? null : fallback;
  }
}
