import {ipush, iremove, iset, redact} from "../frontendlib";
import {animateScroll, scroller} from "react-scroll";
import _ from "lodash";
import {terminalRef} from "../RunCode";
import firebase from "firebase/app";
import "firebase/auth";
// Das Buch kommt seit dem 18.11.2026 (Verschlankung Stufe 2) in zwei Teilen: ein Index mit
// `slug`, `title`, `index` und `step_names` aller zwoelf Seiten (3 519 Byte) und eine Datei je
// Seite mit ihren Schritten. Vorher war es **eine** Datei mit 414 937 Byte, und die kam auf
// jeder Seite mit -- auch im Inhaltsverzeichnis, das eine Liste von Links ist. Begruendung und
// Messung stehen in `scripts/generate_static_files.py` (`schreibe_buch`).
import indexUrl from "./buch_index.json.load_by_url"
import {seitenAdressen} from "./seitenAdressen"
// Titel, Beschreibung, Canonical und Open Graph der angezeigten Seite -- die Begruendung
// steht in `src/seitenkopf.js` (SEO-Durchgang 19.11.2026, Befund 1).
import {setzeKopf} from "../seitenkopf"
import {genannteSeite, istAufgabenanker, kapitelPfad, slugAusPfad} from "../kapiteladresse";
import axios from "axios";
import terms from "../terms.json"
import * as Sentry from "@sentry/react";
import {wrapAsync} from "../frontendlib/sentry";
import pRetry from 'p-retry';
import localforage from "localforage";
import {languageConfig} from "../languages";

export const disableFirebase = !!process.env.REACT_APP_DISABLE_FIREBASE;
export const disableLogin = disableFirebase || !!process.env.REACT_APP_DISABLE_LOGIN;

// EiDL, 17.11.2026 (Abhängigkeitsabbau §N): Hier stand als zweiter Zweig die
// Staging-Konfiguration des Upstreams -- ein achter fremder Web-API-Schluessel und vier weitere
// Nennungen eines fremden Hosts im ausgelieferten Bundle. Der Name des fremden Projekts stand bis
// zum selben Abend noch in diesem Kommentar und damit in der ausgelieferten Quelltextkarte; er
// steht jetzt nur im Plan (§N), der nicht ausgeliefert wird. Dass der Zweig unerreichbar
// ist, hat ihn nicht entfernt, und das ist der lehrreiche Teil: `REACT_APP_FIREBASE_STAGING` ist
// nicht gesetzt, und CRAs DefinePlugin ersetzt nur die REACT_APP_-Variablen, die *gesetzt* sind.
// Ein Zugriff auf eine nicht gesetzte blieb damit ein Zugriff zur Laufzeit, der Ausdruck war zur
// Bauzeit nicht entscheidbar, und terser musste beide Zweige behalten (am Bundle vom 16.11.2026
// gezaehlt: vier Nennungen). Beim Analytics-Zweig weiter unten greift die Ersetzung, weil
// `REACT_APP_DISABLE_FIREBASE=1` gesetzt *ist* -- derselbe Mechanismus, anderes Ergebnis.
//
// Weg kann der Zweig, weil der Staging-Betrieb des Upstreams fuer diesen Fork kein moeglicher
// Zustand ist: `scripts/pruefe_firebase.py` bricht jeden Build ab, in dem
// REACT_APP_FIREBASE_STAGING gesetzt ist, und ein fremdes Projekt koennten wir auch nicht
// benutzen. Bleibt die Konfiguration der Sprache -- die in diesem Fork leer ist (languages.js).
const firebaseConfig = languageConfig.firebaseConfig;
const firebaseApp = !disableFirebase && firebase.initializeApp(firebaseConfig);

let {databaseURL} = firebaseConfig;

if (!disableFirebase && process.env.REACT_APP_USE_FIREBASE_EMULATORS && window.location.hostname === "localhost") {
  // firebase.database().useEmulator("localhost", 9009);
  databaseURL = "http://localhost:9009";
  firebase.auth().useEmulator("http://localhost:9099");
}

let firebaseAnalytics;
export const isProduction = !disableFirebase && window.location.hostname.endsWith("futurecoder.io");
// EiDL: `import "firebase/analytics"` stand statisch im Modulkopf und brachte 31 Module
// (Analytics 10, Installations 21) in das ausgelieferte Bundle -- obwohl `isProduction`
// `!disableFirebase` *und* einen Hostnamen auf futurecoder.io verlangt, bei uns also doppelt
// unmoeglich ist. Google-Analytics-Code auf einer Seite, deren Datenschutzerklaerung sagt, dass
// nichts das Geraet verlaesst, liefern wir auch unausgefuehrt nicht mit. Der `import()` ist
// dynamisch, und weil DefinePlugin `process.env.REACT_APP_DISABLE_FIREBASE` zur Bauzeit durch
// "1" ersetzt, faellt der Zweig samt Chunk aus dem Build; mit Firebase bleibt das Verhalten
// gleich. So seit Stufe C des Abhängigkeitsabbaus.
if (!process.env.REACT_APP_DISABLE_FIREBASE && isProduction) {
  import("firebase/analytics").then(() => {
    firebase.analytics.isSupported().then((isSupported) => {
      if (isSupported) {
        firebaseAnalytics = firebase.analytics(firebaseApp);
      }
    });
  });
}

const initialState = {
  error: null,
  route: "main",
  previousRoute: "main",
  pages: {
    loading_placeholder: {
      title: terms.loading_wait,
      slug: "loading_placeholder",
      index: 0,
      steps: [
        {
          index: 0,
          text: "",
          hints: [],
          name: "loading_placeholder",
          solution: null,
          requirements: null,
        }
      ],
    },
  },
  pageSlugsList: ["loading_placeholder"],
  user: {
    uid: null,
    email: "",
    developerMode: false,
    pagesProgress: {
      loading_placeholder: {
        step_name: "loading_placeholder",
      }
    },
    pageSlug: "loading_placeholder",
  },
  processing: false,
  running: false,
  rechenumgebung: "aus",   // "aus" | "laedt" | "bereit" | "fehler", siehe `starteRechenumgebung` in RunCode.js
  // Der Anker einer Aufgabe aus der Adresse (`aufgabe-1-5`), sonst null; `CourseText` zeigt eine
  // spaetere Aufgabe dann lesbar an (27.11.2026). Gesetzt beim Laden und von `navigate`.
  aufgabenanker: (() => {
    const a = typeof window === "undefined" ? "" : window.location.hash.substring(1);
    return istAufgabenanker(a) ? a : null;
  })(),
  editorContent: "",
  specialMessages: [],
  pastSpecialMessages: [],
  assessmentOpen: false,
  assistant: {
    numHints: 0,
    messageSections: [],
    requestingSolution: 0,
    lastSeenMessageSections: [],
  },
  questionWizard: {
    messages: [],
    requestExpectedOutput: false,
    expectedOutput: "",
  }
};


const {reducer, makeAction, setState, localState, statePush} = redact('book', initialState, {dispatched: true});

export {reducer as bookReducer, setState as bookSetState, localState as bookState, statePush as bookStatePush};

const isLoaded = (state) => state.user.uid && state.pageSlugsList.length > 1

// Der Index ist da, aber die Datei der aufgeschlagenen Seite noch nicht. Bis dahin verhaelt sich
// die App wie vorher waehrend `pages.json` lud: `currentPage()` gibt den Platzhalter, und
// `AppMain` zeigt daraufhin „Wird geladen …" statt den leeren Buchrahmen (der Sprung mit CLS
// 0,3876, siehe App.js). **Beide** Zeiger muessen auf den Platzhalter schauen -- gaebe
// `pageProgress` schon den echten Schrittnamen zurueck, suchte `currentStep` ihn in den
// Schritten des Platzhalters und fand nichts.
const seiteDa = (state) => !!state.pages[state.user.pageSlug]?.steps;

export const currentPage = (state = localState) => {
  if (!isLoaded(state) || !seiteDa(state)) {
    return initialState.pages.loading_placeholder;
  }
  return state.pages[state.user.pageSlug];
};

const pageProgress = (state = localState) => {
  if (!isLoaded(state) || !seiteDa(state)) {
    return initialState.user.pagesProgress.loading_placeholder;
  }
  return state.user.pagesProgress[state.user.pageSlug];
};

export const currentStepName = (state = localState) => pageProgress(state).step_name;
export const currentStep = (state = localState) =>
  _.find(currentPage(state).steps, {name: currentStepName(state)});

export const setPage = (page_slug) => {
  setState("user.pageSlug", page_slug);
  setState("assistant", initialState.assistant);
  afterSetPage(page_slug);
};

// Die Adresse eines Kapitels relativ zur Huelle `/eidl/`: leer fuer die erste Seite (sie IST die
// Huelle), `kapitel/<slug>/` fuer alle anderen. Bis zum 19.11.2026 war es `?page=<slug>`; seit
// dem Vorrendern hat jedes Kapitel einen eigenen Pfad mit einer statischen Seite darunter
// (`kapiteladresse.js`). Ohne die Unterscheidung stuenden zwei Adressen mit demselben Inhalt im
// Index.
const abfrageFuer = (pageSlug, state) =>
  kapitelPfad(pageSlug, state.pageSlugsList?.[0]).replace(/^\/eidl\//, "");

const kopfFuerKapitel = (pageSlug, state = localState) => {
  const seite = state.pages?.[pageSlug];
  if (!seite || pageSlug === "loading_placeholder") return;
  setzeKopf({
    // `kopftitel` traegt nur die erste Seite, die Huelle (23.11.2026, erstes SEO-Audit, Befund 6):
    // ihr Seitentitel „Willkommen zu EiDL interaktiv" ist eine Ueberschrift und kein Suchtitel.
    titel: seite.kopftitel || seite.title,
    beschreibung: seite.beschreibung,
    abfrage: abfrageFuer(pageSlug, state),
  });
};

const afterSetPage = (pageSlug, state = localState) => {
  // Die Seitendatei holen, falls sie noch fehlt. Das ist die einzige Stelle, die es braucht:
  // hier laeuft jeder Weg zu einer Buchseite zusammen -- der erste Aufruf (aus
  // `loadUserAndPages`), der Sprung ueber die Adresszeile (`navigate`) und die zwei Knoepfe
  // „zurueck"/„weiter" (`setPage`). Unter `#toc` wird `afterSetPage` nicht gerufen, und genau
  // darum holt das Inhaltsverzeichnis keine Aufgabe.
  // Ist die Seite da, kommt das Geruest ihrer aktuellen Aufgabe in den Editor, wenn dort Platz ist.
  Promise.resolve(ladeSeite(pageSlug)).then(() => {
    if (localState.user.pageSlug === pageSlug) {
      vorlageEinsetzen();
    }
  }).catch(() => {});
  // Und den Kopf der Seite auf dieses Kapitel stellen: Titel, Beschreibung, kanonische Adresse,
  // Open Graph. Hier und nicht in einer Komponente, weil hier **jeder** Weg zu einem Kapitel
  // vorbeikommt und weil die drei Angaben nichts mit dem Malen zu tun haben. Der Titel und die
  // Beschreibung stehen im Buchindex, liegen also schon vor der Datei des Kapitels bereit
  // (SEO-Durchgang 19.11.2026, Befund 1).
  kopfFuerKapitel(pageSlug, state);
    // Steht man an der ersten Aufgabe, gehoert der Anfang der Seite ins Bild: Titel und Kopfzeile
  // (Vorlesung, Autor). Der Sprung auf `step-text-0` schob das H1 unter die Navigationsleiste,
  // auf dem Telefon um 89 px (27.11.2026, drittes SEO-Audit, SXO 1).
  setTimeout(() =>
      localState.aufgabenanker
        ? zumAnker()
        : currentStep(state).index === 0
        ? animateScroll.scrollToTop({delay: 0, duration: 0})
        : scroller.scrollTo(`step-text-${currentStep(state).index}`, {
          delay: 0,
          duration: 0,
          offset: -60,
        }),
    120,
  )
  updateDatabase({pageSlug});
  schreibeAdresse(pageSlug, state);
}

// Die Adresszeile auf den Pfad des Kapitels stellen, ohne neu zu laden. Bis zum 19.11.2026 stand
// hier `window.location.hash = pageSlug` -- die Adresse war `/eidl/#<slug>`, und die hat keine
// eigene Seite. Jetzt steht in der Zeile die kanonische Adresse mit dem vorgerenderten Text, also
// genau die, die man teilen will.
//
// Ersetzt oder neu: ein NEUER Eintrag in der Chronik nur dann, wenn die Adresse vorher ein
// ANDERES Kapitel nannte -- das ist ein Wechsel von hier nach dort, und „zurueck" soll ihn
// rueckgaengig machen. Nannte sie dasselbe Kapitel (als Anker aus dem Inhaltsverzeichnis, als
// alte Abfrage) oder gar keins (die Huelle beim Wiederkommen), wird die Adresse an Ort und Stelle
// umgeschrieben: sonst fuehrte „zurueck" auf eine Adresse, die sofort wieder hierher springt.
//
// Andere Abfrageparameter bleiben stehen: `?mod=1` schaltet den Moderationsmodus ein
// (`eidl/Moderation.js`), und ein Neuladen soll ihn nicht verlieren. Nur `page` faellt weg --
// es ist die alte Form dessen, was jetzt der Pfad sagt.
const schreibeAdresse = (pageSlug, state) => {
  const {pathname, search, hash} = window.location;
  const rest = new URLSearchParams(search);
  rest.delete("page");
  const ziel = kapitelPfad(pageSlug, state.pageSlugsList?.[0]) + (rest.toString() ? `?${rest}` : "");
  if (pathname + search === ziel && !hash) return;
  const vorher = genannteSeite(specialHash) || (pathname === "/eidl/" ? state.pageSlugsList?.[0] : null);
  const anderes = vorher && vorher !== pageSlug && _.includes(state.pageSlugsList, vorher);
  window.history[anderes ? "pushState" : "replaceState"](null, "", ziel);
};

export const specialHash = (hash) => ["toc", "ide", "question"].includes(hash);

export const navigate = () => {
  const hash = window.location.hash.substring(1);
  // Ein Aufgabenanker nennt keine Seite (`kapiteladresse.js`): merken und hinspringen, sonst nichts.
  if (istAufgabenanker(hash)) {
    setState("aufgabenanker", hash);
    zumAnker();
    return;
  }
  setState("previousRoute", localState.route)
  if (specialHash(hash)) {
    setState("route", hash);
    // Das Inhaltsverzeichnis ist **dieselbe Adresse** wie `/eidl/` -- ein Fragment ist für eine
    // Suchmaschine kein Teil der Adresse. Also kanonisch die Hülle, und ein Titel, der sagt,
    // wo man ist (das liest ein Mensch im Tab und in der Chronik, und eine Vorlesestimme sagt
    // ihn beim Wechsel an). `#ide` und `#question` bleiben beim Kapitel: das sind Ansichten
    // derselben Arbeit und keine anderen Orte.
    if (hash === "toc") {
      setzeKopf({titel: terms.table_of_contents, abfrage: ""});
    }
  } else if (_.includes(localState.pageSlugsList, hash)) {
    setState("route", "main");
    setPage(hash);
  } else if (!hash) {
    // Ohne Anker nennt der PFAD das Kapitel -- „zurueck" aus dem Inhaltsverzeichnis
    // (`/eidl/kapitel/A/#toc` -> `/eidl/kapitel/A/`) oder zwischen zwei Kapiteln, die
    // `schreibeAdresse` als eigene Eintraege angelegt hat. Die Huelle `/eidl/` ist dort die
    // erste Seite: als eigener Eintrag steht sie nur in der Chronik, wenn sie das war.
    const slug = slugAusPfad()
      || (window.location.pathname === "/eidl/" ? localState.pageSlugsList[0] : null);
    if (slug && _.includes(localState.pageSlugsList, slug)) {
      setState("route", "main");
      if (slug !== localState.user.pageSlug) {
        setPage(slug);
      }
    }
  }
};
window.addEventListener("hashchange", navigate);
// Pfade wechseln ohne `hashchange`: `schreibeAdresse` legt Kapitelwechsel als eigene Eintraege
// an, und „zurueck" dorthin meldet sich nur hier.
window.addEventListener("popstate", navigate);

export const setPageIndex = (pageIndex) => {
  setPage(localState.pageSlugsList[pageIndex]);
};

export const movePage = (delta) => {
  setPageIndex(currentPage().index + delta);
};

// Das Geruest einer Aufgabe im Editor (27.11.2026, Maßstab für Aufgabentexte).
//
// Der Editor gehoert in futurecoder der ganzen Sitzung, nicht einer Aufgabe: sein Inhalt bleibt
// beim Seitenwechsel stehen und wird gespeichert. Ein Geruest darf darum nur dorthin, wo nichts
// Eigenes steht -- in einen leeren Editor oder einen, in dem noch unveraendert das zuletzt
// eingesetzte Geruest steht. Was jemand selbst getippt hat, ueberschreibt es nie. Welches Geruest
// zuletzt eingesetzt wurde, merkt sich der Browser, damit das auch nach einem Neuladen gilt.
const VORLAGE_SCHLUESSEL = "eidl-vorlage-zuletzt";
const merkeVorlage = (vorlage) => {
  try { localStorage.setItem(VORLAGE_SCHLUESSEL, vorlage); } catch (e) { /* ohne Speicher */ }
};
const zuletztVorlage = () => {
  try { return localStorage.getItem(VORLAGE_SCHLUESSEL); } catch (e) { return null; }
};

export const vorlageEinsetzen = () => {
  const step = currentStep();
  const vorlage = step && step.vorlage;
  if (!vorlage) {
    return;
  }
  const jetzt = localState.editorContent || "";
  if (jetzt === vorlage) {
    return;
  }
  if (jetzt.trim() === "" || jetzt === zuletztVorlage()) {
    merkeVorlage(vorlage);
    setEditorContent(vorlage);
  }
};

export const moveStep = (delta) => {
  const stepIndex = currentStep().index + delta;
  const step = currentPage().steps[stepIndex];
  if (!step) {
    return;
  }

  if (delta > 0) {
    animateStep(stepIndex);
    // Der Code der geloesten Aufgabe gehoert nicht in die naechste: er bleibt oben im Text stehen,
    // im Editor stiftet er nur Verwirrung (Usability-Durchgang 001, Befund 7). Seit dem 27.11.2026
    // steht dort stattdessen das Geruest der naechsten Aufgabe, wo sie eins hat.
    merkeVorlage(step.vorlage || "");
    setEditorContent(step.vorlage || "");
  }
  setUserStateAndDatabase(["pagesProgress", localState.user.pageSlug, "step_name"], step.name);
  setState("assistant", initialState.assistant);
};

// Bittet das System um weniger Bewegung, faellt das Hereingleiten des neuen Schritts weg, und es
// bleibt nur die Farbblende; gescrollt wird dann ohne Gleiten (ui-behaviors/motion,
// Prüfung gegen Modern Web Guidance, Punkt 5, 22.11.2026). Die Uebergaenge im Stylesheet regelt `main.scss`.
export const wenigBewegung = () =>
  typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

const animateStep = (stepIndex) => {
  const stepDiv = document.getElementById(`step-text-${stepIndex}`);
  if (stepDiv) {
    stepDiv.style.animation = wenigBewegung()
      ? 'next-step-flash 3s ease-out'
      : 'next-step-transition 0.7s ease-out, next-step-flash 3s ease-out 0.7s';
  }
}

// Seiten, deren Datei schon da ist. Gebraucht, weil Index und Seite parallel geholt werden und
// die Reihenfolge nicht festliegt: kommt die Seite zuerst, hat `loadPage` noch keinen Index zum
// Hineinlegen, und `loadPages` holt sie sich von hier.
const geholteSeiten = {};
const laufendeSeiten = {};

const loadPages = makeAction(
  "LOAD_PAGES",
  (state, {value: {pages, pageSlugsList}}) => {
    const mitSchritten = {...pages};
    Object.entries(geholteSeiten).forEach(([slug, seite]) => {
      if (mitSchritten[slug]) {
        mitSchritten[slug] = {...mitSchritten[slug], ...seite};
      }
    });
    return loadUserAndPages({
      ...state,
      pages: mitSchritten,
      pageSlugsList,
    });
  },
)

const loadPage = makeAction(
  "LOAD_PAGE",
  (state, {value: {slug, seite}}) => {
    if (!state.pages[slug] || state.pages[slug].steps) {
      return state;   // Index noch nicht da (dann holt `loadPages` sie), oder schon drin
    }
    const pages = {...state.pages, [slug]: {...state.pages[slug], ...seite}};
    // Noch einmal durch `loadUserAndPages`, und zwar absichtlich: erst jetzt gibt
    // `currentStep()` den echten Schritt her, und `afterSetPage` springt dorthin. Ohne diese
    // Zeile blieb die Seite oben stehen, auch wenn die Studierende bei Schritt 9 war -- ein
    // Mangel, den kein Bildvergleich gefunden haette, weil Bilder bei Schritt 0 entstehen.
    return loadUserAndPages({...state, pages});
  },
)

const ladeSeite = (slug) => {
  const adresse = seitenAdressen[slug];
  if (!adresse || laufendeSeiten[slug]) {
    return laufendeSeiten[slug];
  }
  laufendeSeiten[slug] = pRetry(() => wrapAsync(axios.get, "axios_get")(adresse), {retries: 3})
    .then((antwort) => {
      geholteSeiten[slug] = antwort.data;
      loadPage({slug, seite: antwort.data});
    });
  return laufendeSeiten[slug];
}

const debouncedSaveEditorContent = _.debounce(
  editorContent => updateDatabase({editorContent}),
  3000,
  {maxWait: 15000},
);

export function setEditorContent(editorContent) {
  setState("editorContent", editorContent);
  // noinspection JSValidateTypes
  debouncedSaveEditorContent(editorContent);
}

pRetry(() => wrapAsync(axios.get, "axios_get")(indexUrl), {retries: 3})
  .then((response) => loadPages(response.data));

// Und die aufgeschlagene Seite gleich mit, parallel zum Index statt dahinter. Welche es ist,
// steht in der Adresse -- im Anker (`#EiDL_0_Vektoren`) oder in der alten Form (`?page=…`).
// Steht dort nichts, kommt die Seite einen Umlauf spaeter aus `afterSetPage`; das ist der erste
// Besuch ohne Anker, und dort wartet ohnehin der Index.
{
  const gesucht = genannteSeite(specialHash);
  if (gesucht) {
    ladeSeite(gesucht);
  }
}

const loadUser = makeAction(
  "LOAD_USER",
  (state, {value: {editorContent, ...user}}) => {
    state = iset(state, "editorContent", state.editorContent || editorContent || "");
    return loadUserAndPages({...state, user}, state.user);
  },
);

// Reset state to clear out user data
export const signOut = makeAction(
  "SIGN_OUT",
  (state) => {
    return loadUserAndPages({
      ...state,
      editorContent: "",
      user: {
        ...initialState.user,
        // Avoid an empty user.uid so that this cleared state is saved to the local store,
        // so signing out has an effect even when offline.
        ...initialUser,
        // Stay on the current page, rather than the initial loading_placeholder which breaks.
        pageSlug: state.user.pageSlug,
      }
    }, {});
  },
);

if (!disableFirebase) {
  firebase.auth().onAuthStateChanged(async (user) => {
    if (user) {
      // TODO ideally we'd set a listener on the user instead of just getting it once
      //   to sync changes made on multiple devices
      await updateUserData(user);
    } else {
      await firebase.auth().signInAnonymously();
    }
  });
}

export const updateUserData = async (user) => {
  Sentry.setUser({id: user.uid});
  const userData = await databaseRequest("GET");
  // loadUser should be called on the local store data first
  // for proper merging with the firebase user data in loadUserAndPages
  await loadUserFromLocalStorePromise;
  loadUser({
    uid: user.uid,
    email: user.email,
    ...userData,
  });
}

export const initialUser = {uid: "__futurecoder_offline__"}

export const localStore = localforage.createInstance({name: "futurecoder"});

const loadUserFromLocalStorePromise = localStore.getItem("user").then(user => {
  loadUser(user || initialUser);
});

export const databaseRequest = wrapAsync(async function databaseRequest(method, data={}, endpoint="users") {
  if (disableFirebase) {
    return;
  }
  const currentUser = firebase.auth().currentUser;
  if (!currentUser) {
    return;
  }
  const auth = await currentUser.getIdToken();
  const response = await pRetry(() =>
      axios.request({
        url: `${databaseURL}/${endpoint}/${currentUser.uid}.json`,
        params: {auth},
        method,
        data,
      }),
    {retries: 3},
  )
  return response.data;
});

export const updateDatabase = (updates) => {
  return databaseRequest("PATCH", updates);
}

const setUserStateAndDatabase = (path, value) => {
  if (typeof path === "string") {
    path = [path];
  }
  setState(["user", ...path], value);
  updateDatabase({[path.join("/")]: value});
}

let loadedPromiseResolve;
export const loadedPromise = new Promise((resolve) => {loadedPromiseResolve = resolve});

const loadUserAndPages = (state, previousUser = {}) => {
  if (!isLoaded(state)) {
    return state;
  }
  let {
    user: {pagesProgress, pageSlug, developerMode},
    pages,
    pageSlugsList
  } = state;

  developerMode = developerMode || previousUser.developerMode || false;
  const updates = {developerMode};

  const hash = window.location.hash.substring(1);

  // EINE AUSDRUECKLICH GENANNTE SEITE GEWINNT GEGEN DIE GEMERKTE (19.11.2026, SEO-Durchgang).
  // Vorher kam diese Abfrage erst zum Zug, wenn gar keine Seite bekannt war -- also nur beim
  // allerersten Besuch. Gemessen: ein frischer Browser landete auf `/eidl/?page=EiDL_6_…`
  // richtig, ein Browser, der schon einmal hier war, landete auf **seiner** letzten Seite. Ein
  // geteilter Link auf ein Kapitel funktionierte damit fuer niemanden, der die Seite kennt --
  // und das sind gerade die Studierenden, die ihn weitergeben. Gefunden hat es
  // `eidl/e2e/indexierbar.js`, und zwar als Nebenwirkung: die Probe besucht zwoelf Kapitel in
  // **einem** Kontext, und ab dem zweiten war der Titel der der ersten Seite.
  //
  // Die Reihenfolge ist jetzt: was in der Adresse steht (Anker oder `?page=`), dann das
  // Gemerkte, dann die erste Seite. Der Anker ist dabei unverfaenglich, weil die App ihn selbst
  // setzt -- beim Neuladen steht dort dieselbe Seite, die auch gemerkt ist.
  // Seit dem 19.11.2026 auch der PFAD (`/eidl/kapitel/<slug>/`): Anker vor Pfad vor Abfrage.
  const genannt = _.includes(pageSlugsList, hash)
    ? hash
    : (slugAusPfad() || new URLSearchParams(window.location.search).get("page"));
  if (genannt && _.includes(pageSlugsList, genannt)) {
    pageSlug = genannt;
  } else if (!pageSlug) {
    if (previousUser.uid && previousUser.pageSlug !== "loading_placeholder") {
      pageSlug = previousUser.pageSlug;
    } else {
      pageSlug = pageSlugsList[0];
    }
  }

  pagesProgress = {...(pagesProgress || {})};
  pageSlugsList.forEach(slug => {
    // `step_names` statt `steps`: seit dem Schnitt an `pages.json` (18.11.2026) liegen die
    // Schritte nicht mehr fuer alle zwoelf Seiten bereit, die Namen schon -- und mehr brauchte
    // diese Schleife nie. Vorher stand hier `steps[0].name`, das ist `step_names[0]`, und
    // `_.find(steps, {name})?.index` ist die Stelle desselben Namens in `step_names`.
    const step_names = pages[slug].step_names;
    let step_name = pagesProgress[slug]?.step_name || step_names[0];
    const progress = previousUser.pagesProgress?.[slug];
    if (progress) {
      const findStepIndex = (name) => Math.max(step_names.indexOf(name), 0)
      const previousIndex = findStepIndex(progress.step_name);
      const currentIndex =  findStepIndex(step_name);
      if (previousIndex > currentIndex) {
        step_name = progress.step_name;
        updates[`pagesProgress/${slug}/step_name`] = step_name;
      }
    }
    pagesProgress[slug] = {step_name};
  });

  migrateUserState(pages, pagesProgress, updates);

  updateDatabase(updates);

  state = {...state, user: {...state.user, pagesProgress, pageSlug, developerMode}};
  if (!specialHash(hash)) {
    afterSetPage(pageSlug, state);
  }

  loadedPromiseResolve();

  return state;
}

function migrateUserState(pages, pagesProgress, updates) {
  const oldSlug = "GettingElementsAtPosition";
  const newSlug = "GettingElementsAtPositionExercises";
  if (!pages[oldSlug] || !pagesProgress[oldSlug]) return;  // EiDL: Upstream-Seiten gibt es nicht
  const {step_name} = pagesProgress[oldSlug];
  if (!pages[oldSlug].step_names.includes(step_name)) {
    pagesProgress[oldSlug] = {step_name: "final_text"};
    pagesProgress[newSlug] = {step_name};
    updates[`pagesProgress/${oldSlug}/step_name`] = "final_text";
    updates[`pagesProgress/${newSlug}/step_name`] = step_name;
  }
}

export const showHint = makeAction(
  'SHOW_HINT',
  (state) => iset(state, "assistant.numHints", state.assistant.numHints + 1),
);

export const openAssessment = makeAction(
  'OPEN_ASSESSMENT',
  (state) => {
    state = iset(state, "assessmentOpen", true);
    state = iset(state, "assistant.lastSeenMessageSections", state.assistant.messageSections);
    return state;
  },
);

// Nach dem Bestehen zu „Geschafft“ und zur Auflösung des eben bestandenen Schritts, nicht zur
// naechsten Aufgabe (27.11.2026, drittes SEO-Audit, SXO 3): `currentStep()` ist hier schon der
// naechste, das Gesuchte steht also einen davor. Weiter geht es mit `zuSchritt` (Knopf „Weiter
// zu 1.2 →“ in `PassedStep`). Der Name bleibt, damit die Stelle unten nicht wandert.
const bewegung = () => ({duration: wenigBewegung() ? 0 : 1000, smooth: !wenigBewegung(), offset: -60});

export const scrollToNextStep = () => {
  setTimeout(() => {
      const bestanden = `bestanden-${currentStep().index - 1}`;
      scroller.scrollTo(document.getElementById(bestanden) ? bestanden : `step-text-${currentStep().index}`,
        bewegung());
    },
    500,
  )
};

// Zum Schritt, der den Aufgabenanker traegt, sobald er sichtbar gemalt ist (die Seitendatei kann
// noch unterwegs sein, und bis dahin steht nur der vorgerenderte, verborgene Text da).
export const zumAnker = (versuch = 0) => {
  const anker = localState.aufgabenanker;
  const schritt = anker && document.getElementById(anker)?.closest('[id^="step-text-"]');
  if (schritt && schritt.offsetParent) {
    scroller.scrollTo(schritt.id, {delay: 0, duration: 0, offset: -60});
  } else if (anker && versuch < 15) {
    setTimeout(() => zumAnker(versuch + 1), 200);
  }
};

// „Zur aktuellen Aufgabe“ unter dem Hinweis einer Vorschau: Anker aus Zustand und Adresse nehmen,
// dann ist die Vorschau weg, und zur Aufgabe, an der man steht.
export const zurAktuellenAufgabe = () => {
  setState("aufgabenanker", null);
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
  zuSchritt(currentStep().index);
};

// Der Knopf „Weiter zu …“: zum Schritt `index`, und der Fokus auf seine Ueberschrift, damit eine
// Tastatur oder Vorlesestimme dort weitermacht und nicht auf dem verschwundenen Knopf steht.
export const zuSchritt = (index) => {
  scroller.scrollTo(`step-text-${index}`, bewegung());
  const ueberschrift = document.querySelector(`#step-text-${index} h2`);
  if (ueberschrift) {
    ueberschrift.setAttribute("tabindex", "-1");
    ueberschrift.focus({preventScroll: true});
  }
};

export const ranCode = makeAction(
  'RAN_CODE',
  (state, {value}) => {
    // Hier stand der Zustandsautomat der Vorhersage-Auswahl (`prediction`). Sie ist am
    // 18.11.2026 entfernt worden, weil kein Schritt dieses Korpus sie je ausgeloest hat --
    // `choices` war auf allen 126 Schritten `null`, der Zweig lief also immer in den
    // Zustand "hidden". Was bleibt, ist das, was auch vorher lief.
    if (value.passed) {
      scrollToNextStep();
      state = {...state, assistant: initialState.assistant};
    }

    if (state.route === "question") {
      if (value.question_wizard_status === "expected_output") {
        state = iset(state, "questionWizard.requestExpectedOutput", true);
        state = iset(state, "questionWizard.messages", []);
      } else if (value.question_wizard_status === "messages") {
        state = iset(state, "questionWizard.messages", value.messages);
      }
    } else {
      state = iset(state, "assistant.messageSections", value.message_sections);
      if (state.assessmentOpen) {
        state = iset(state, "assistant.lastSeenMessageSections", value.message_sections);
      }
    }

    return state;
  },
);

// 'Special messages' currently only means the "don't copy" popup.
// It used to be all kinds of messages, but those coming from the Python checker
// (now called 'messageSections') have been moved into the assistant.
const addSpecialMessageToState = (state, message) => {
  if (message && state.pastSpecialMessages.indexOf(message) === -1) {
      animateScroll.scrollToBottom({duration: wenigBewegung() ? 0 : 1000, delay: 500, smooth: !wenigBewegung()});
      state = ipush(state, "specialMessages", message);
      state = ipush(state, "pastSpecialMessages", message);
    }
  return state;
}

export const addSpecialMessage = makeAction(
  'ADD_SPECIAL_MESSAGE',
  (state, {value}) => addSpecialMessageToState(state, value)
)

export const closeSpecialMessage = makeAction(
  'CLOSE_SPECIAL_MESSAGE',
  (state, {value}) => iremove(state, "specialMessages", value)
)

export const revealSolutionToken = makeAction(
  "REVEAL_SOLUTION_TOKEN",
  (state) => {
    const solution_path = ["pages", state.user.pageSlug, "steps", currentStep(state).index, "solution"];
    const indices_path = [...solution_path, "maskedIndices"]
    const indices = _.get(state, indices_path);
    if (!indices.length) {
      return state;
    }
    state = iremove(state, indices_path, 0);
    state = iset(state, [...solution_path, "mask", indices[0]], false);
    return state;
  }
)

export const setDeveloperMode = (value) => {
  setUserStateAndDatabase("developerMode", value);
}

export const reorderSolutionLines = makeAction(
  "REORDER_SOLUTION_LINES",
  (state, {startIndex, endIndex}) => {
    const path = ["pages", state.user.pageSlug, "steps", currentStep(state).index, "solution", "lines"];
    const result = Array.from(_.get(state, path));
    const [removed] = result.splice(startIndex, 1);
    result.splice(endIndex, 0, removed);
    return iset(state, path, result);
  },
  (startIndex, endIndex) => ({startIndex, endIndex})
)

export function logEvent(name, data = {}) {
  console.log("Logging event", name, data);
  firebaseAnalytics?.logEvent(name, data);
}

export function postCodeEntry(codeEntry) {
  // Disabling for now because this data isn't used.
  // const {user: {developerMode}, route, assistant: {numHints, requestingSolution}} = localState;
  // codeEntry = {
  //   ...codeEntry,
  //   state: {
  //     developerMode,
  //     page_route: route,
  //     num_hints: numHints,
  //     requesting_solution: requestingSolution,
  //   },
  //   timestamp: new Date().toISOString(),
  // };
  // console.log("Posting code entry", codeEntry);
  // if (isProduction) {
  //   databaseRequest("POST", codeEntry, "code_entries").catch(e => console.error(e));
  // }
}
