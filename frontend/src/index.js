import React from 'react';
import {createRoot} from 'react-dom/client';
import {App} from './App';
import "./store";
import {ErrorBoundary} from "./Feedback";


import * as serviceWorkerRegistration from './serviceWorkerRegistration';


// React 18: `ReactDOM.render` aus `react-dom` gibt es nicht mehr, der Einstieg ist `createRoot` aus
// `react-dom/client` (Abhängigkeitsabbau §M). Das ist die einzige Stelle im Quelltext, die der
// Sprung von 17 auf 18 verlangt hat -- dieses Projekt benutzt kein `findDOMNode`, keine
// `defaultProps` an Funktionskomponenten, keine Zeichenketten-Refs und kein `ReactDOM.hydrate`.
//
// Kein `StrictMode`: der Upstream hatte keinen, und einen einzuführen wäre keine Wartung, sondern
// eine Änderung am Laufzeitverhalten -- React ruft darin Effekte doppelt auf, und
// `react-beautiful-dnd` 13 verträgt das bekanntlich nicht.
const root = createRoot(document.getElementById("root"));
// Ohne `Provider`: es gibt genau einen Store, und `connect` aus `kleinerStore.js` kennt ihn
// direkt (Verschlankung Stufe 3, Punkt 3). Der Import oben legt ihn an, bevor gerendert wird.
root.render(
  <ErrorBoundary>
    <App/>
  </ErrorBoundary>
);

// Always run the service worker (even in dev) (but it only enables PWA-style precaching depending on an env variable)
serviceWorkerRegistration.register();
