// Ersatz fuer `react-firebaseui/StyledFirebaseAuth`, solange REACT_APP_DISABLE_FIREBASE gesetzt
// ist. Begruendung und Weg stehen in `firebase_aus.js`; hier nur, was an diesem Paket besonders
// ist: an `react-firebaseui` haengt `firebaseui`, und an `firebaseui` haengt
// `google-closure-library`. Gemessen am 16.11.2026 waren das zusammen 70 Module und 1378 kB
// Quelltext im ausgelieferten Bundle -- der groesste Einzelposten ueberhaupt, groesser als das
// Firebase-SDK selbst, fuer eine Anmeldeflaeche, die `HeaderLoginInfo` nie rendert, weil es bei
// `disableLogin` vorher `null` zurueckgibt.
//
// Diese Komponente wirft, wenn sie doch gerendert wird. Das ist Absicht: die Fehlergrenze aus
// `sentry_aus.jsx` faengt es und zeigt die Meldung lesbar auf der Fehlerseite an, statt dass eine
// leere Flaeche dasteht, in der sich niemand anmelden kann, ohne zu erfahren, warum.
//
// Nachgemessen am fertigen Bundle: diese Datei liegt *gar nicht* darin -- weder als Modul in der
// Source Map noch als Zeichenkette ihrer Meldung. Der Grund ist aufschlussreich. Der Riegel
// `if (disableLogin) return null;` in HeaderLoginInfo.jsx war immer richtig; was die Entfernung
// verhinderte, war, dass `react-firebaseui/StyledFirebaseAuth` ein vorgebuendeltes Paket mit
// eigener webpack-Laufzeit ist, also Nebenwirkungen hat und darum nicht wegfallen darf. Sobald der
// Name auf ein nebenwirkungsfreies ES-Modul zeigt, reicht derselbe Riegel: terser wertet
// `disableLogin` zu true aus, wirft den Rest der Funktion weg, und mit der letzten Verwendung
// faellt auch dieses Modul. Der Ersatz kostet also nichts und ist trotzdem die Reissleine, falls
// der Riegel verschwindet -- `scripts/pruefe_firebase.py` prueft deshalb auch, dass er dasteht.
//
// Gemessen wird das von `eidl/e2e/kein_firebase.js` (kein Anmeldeknopf, kein Abmeldeknopf, keine
// Fehlerseite, und die Beschriftungen stehen trotzdem im Bundle, damit die Probe fehlschlagen
// kann) und von `eidl/e2e/ui_befunde.js` (die Fehlergrenze selbst).

const StyledFirebaseAuth = () => {
  throw new Error(
    "[EiDL] Die Anmeldeflaeche (react-firebaseui) ist nicht gebaut. Firebase ist in diesem Build "
    + "abgeschaltet (REACT_APP_DISABLE_FIREBASE=1), deshalb liegt weder firebaseui noch "
    + "google-closure-library im Bundle: frontend/src/firebaseui_aus.jsx steht an ihrer Stelle. "
    + "Dass diese Komponente gerendert wurde, heisst, dass HeaderLoginInfo nicht mehr bei "
    + "`disableLogin` abbricht. Warum, steht im Kopf von frontend/src/firebase_aus.js.");
};

export default StyledFirebaseAuth;
