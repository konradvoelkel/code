// Ersatz fuer `firebase/app` und `firebase/auth`, solange REACT_APP_DISABLE_FIREBASE gesetzt ist.
//
// Warum es das gibt (Abhängigkeitsabbau, Stufe C, Schritt 4): Firebase ist in diesem Fork
// abgeschaltet, und zwar nicht halb -- `disableFirebase` ist true, also laeuft kein
// `initializeApp`, kein `onAuthStateChanged`, keine anonyme Anmeldung, und `HeaderLoginInfo`
// gibt `null` zurueck. Im ausgelieferten Bundle lag das SDK trotzdem: am 16.11.2026 gemessen
// 90 Module und 1223 kB Quelltext, davon `@firebase/auth` allein 64 Module und 893 kB. Die
// Importe stehen statisch im Modulkopf von drei Dateien (`App.js`, `book/store.js`,
// `components/HeaderLoginInfo.jsx`), also nimmt sie kein Toter-Code-Entferner weg -- auch dann
// nicht, wenn jeder Aufruf dahinter nachweislich unerreichbar ist.
//
// Statt in drei Upstream-Dateien die Importe umzubauen, leitet `craco.config.js` die *Namen*
// `firebase/app` und `firebase/auth` hierher um. Mit eingeschaltetem Firebase gilt die Umleitung
// nicht und das echte SDK wird gebaut; die Divergenz zum Upstream ist eine Zeile im Build und
// keine in seinem Quelltext. Derselbe Weg wie bei `sentry_aus.jsx` am selben Tag.
//
// Jeder Name hier ist eine Reissleine, kein Ersatzverhalten. Wird doch etwas aufgerufen, dann
// wurde ein Zweig unerreichbar geglaubt, der es nicht ist -- und dann ist ein lauter Fehler mit
// Begruendung besser als eine Anmeldung, die stillschweigend nichts tut. `scripts/pruefe_firebase.py`
// prueft vor dem Build, dass jedes `firebase.<name>` aus dem Quelltext hier vorkommt, und nach dem
// Build, dass im Bundle kein Modul und keine Spur des SDK mehr liegt.

const GRUND =
  "Firebase ist in diesem Build abgeschaltet (REACT_APP_DISABLE_FIREBASE=1), deshalb liegt das "
  + "SDK nicht im Bundle: frontend/src/firebase_aus.js steht an seiner Stelle. Dass diese Stelle "
  + "erreicht wurde, heisst, dass ein Zweig laeuft, der hinter `disableFirebase` oder "
  + "`disableLogin` liegen sollte. Warum, steht im Kopf von frontend/src/firebase_aus.js.";

const reissleine = (was) => () => {
  throw new Error(`[EiDL] ${was} ist nicht gebaut. ${GRUND}`);
};

// `firebase.auth` wird im Quelltext auf zwei Weisen benutzt: als Funktion (`firebase.auth()` in
// App.js und book/store.js) und als Namensraum (`firebase.auth.EmailAuthProvider.PROVIDER_ID` in
// HeaderLoginInfo.jsx). Beides muss dastehen, sonst bricht schon das Buendeln.
const auth = reissleine("firebase.auth()");
auth.EmailAuthProvider = {PROVIDER_ID: "__firebase_nicht_gebaut__"};

// `firebase.analytics` steht in book/store.js in einem Zweig, den webpack zur Bauzeit entfernt
// (`!process.env.REACT_APP_DISABLE_FIREBASE && isProduction`). Der Name steht hier trotzdem: die
// Pruefung liest den Quelltext, nicht den Build, und soll nicht an einem Zweig vorbeisehen, der
// morgen anders aussieht.
const analytics = reissleine("firebase.analytics()");
analytics.isSupported = reissleine("firebase.analytics.isSupported()");

const firebase = {
  initializeApp: reissleine("firebase.initializeApp()"),
  auth,
  analytics,
};

export default firebase;
