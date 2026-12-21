// Die Sprachen, in denen diese Software gebaut werden kann. Was hier *nicht* mehr steht, ist der
// Punkt dieser Datei (Abhängigkeitsabbau §N, 17.11.2026):
//
// Der Upstream betreibt je Sprache ein eigenes Firebase-Projekt und hielt dessen Zugangsdaten
// hier als Daten: Web-API-Schluessel, Auth-Domain, Datenbank-Adresse, Projekt- und App-Kennung
// und die Google-Analytics-Kennung, siebenmal. Seit Stufe C liegt kein Firebase-SDK mehr im
// Bundle, die Werte waren also untaetig; ausgeliefert wurden sie trotzdem. Am ausgelieferten
// Bundle vom 16.11.2026 gezaehlt: acht Web-API-Schluessel (sieben von hier, einer aus
// `book/store.js`), sieben Analytics-Kennungen und 16 Nennungen fremder Firebase-Hosts. Die
// Werte selbst stehen in §N des Plans, nicht hier -- diese Datei wird ausgeliefert, und zwar
// mitsamt ihren Kommentaren: `main.<hash>.js.map` enthaelt den Originalquelltext.
//
// Untaetig ist nicht dasselbe wie nicht da. Es sind fremde Kennungen fremder Projekte, sie nennen
// fremde Hosts, und sie stehen in einer Auslieferung, deren Datenschutzerklaerung sagt, dass
// nichts das Geraet verlaesst. Wer das Bundle durchsucht, findet Analytics-Kennungen in einer
// Seite, die keine Analytik hat -- und muss uns glauben, dass sie nichts tun. Also raus:
// geblieben ist, was die Software braucht (`code`, `name`, `url`, `visible`), und das ist die
// Zuordnung der Sprache beim Bauen. `scripts/pruefe_firebase.py` prueft seit demselben Tag beide
// Seiten -- hier darf keine Kennung zurueckkommen, und im fertigen Bundle darf keine stehen,
// Quelltextkarte eingeschlossen.
//
// Mit eingeschaltetem Firebase hat damit keine Sprache mehr eine Konfiguration. Das ist richtig
// so: dieser Fork hat kein Firebase-Projekt, und die Konfiguration eines fremden zu erben war der
// Befund vom 13.11.2026. Der Wurf weiter unten sagt das dann laut.
const languages = [
  {
    code: 'en',
    name: 'English',
    url: 'https://futurecoder.io/',
    visible: true,
  },
  {
    code: 'es',
    name: 'Español',
    url: 'https://es.futurecoder.io/',
    visible: true,
  },
  {
    code: 'fr',
    name: 'Français',
    url: 'https://fr.futurecoder.io/',
    visible: true,
  },
  {
    code: 'es-latam',
    name: 'Español (Argentina)',
    url: 'https://es-latam.futurecoder.io/',
    visible: false,
  },
  {
    code: 'pl',
    name: 'Polski',
    url: 'https://pl.futurecoder.io/',
    visible: true,
  },
  {
    code: 'ta',
    name: 'தமிழ்',
    url: 'https://ta.futurecoder.io/',
    visible: true,
  },
  {
    code: 'zh',
    name: '中文',
    url: 'https://zh.futurecoder.io/',
    visible: true,
  },
  // EiDL: deutsche Oberflaeche. Kein eigenes Firebase-Projekt -- in diesem Fork ist Firebase aus,
  // und languages.js faellt sonst auf die Konfiguration des ersten Eintrags zurueck.
  {
    code: 'de',
    name: 'Deutsch',
    url: 'https://code.konradvoelkel.com/',
    visible: false,
  }
];

export let language = process.env.REACT_APP_LANGUAGE;
export let languageConfig = languages.find((l) => l.code === language);
if (!languageConfig) {
  languageConfig = languages[0];
  language = languageConfig.code;
}

// EiDL, 14.11.2026: kein stiller Rueckfall mehr auf die Konfiguration des ersten Eintrags.
// Upstream erbt eine Sprache ohne eigenes Firebase-Projekt die von futurecoder.io -- in diesem Fork
// ist das genau der falsche Vorgabewert: `de` hat keine eigene Konfiguration, und mit eingeschaltetem
// Firebase wuerden Studierende anonym beim Upstream angemeldet und ihr Fortschritt dorthin
// geschrieben. (Sicherheitsaudit 13.11.2026, Befund „Firebase-Rueckfall".)
// Ist Firebase aus, gibt es nichts zu erben: ein leeres Objekt, damit `let {databaseURL} = ...`
// in store.js nicht ueber `undefined` stolpert. Ist Firebase an und fehlt die Konfiguration, ist das
// ein Fehler und kein Vorgabewert -- lieber beim Laden laut scheitern als leise fremdanmelden.
// Seit dem 17.11.2026 (§N) gilt das fuer *jede* Sprache und nicht mehr nur fuer `de`: die fremden
// Konfigurationen stehen nicht mehr in dieser Datei. Mit eingeschaltetem Firebase faellt dieser
// Build also absichtlich aus, bis dieser Fork ein eigenes Projekt hat.
if (!languageConfig.firebaseConfig) {
  if (process.env.REACT_APP_DISABLE_FIREBASE) {
    languageConfig.firebaseConfig = {};
  } else {
    throw new Error(
      `languages.js: Sprache '${language}' hat keine firebaseConfig, und Firebase ist nicht ` +
      `abgeschaltet. Fruehere Fassungen haben hier die Konfiguration von futurecoder.io geerbt. ` +
      `Entweder REACT_APP_DISABLE_FIREBASE setzen oder der Sprache ein eigenes Firebase-Projekt geben.`);
  }
}

// EiDL: keine Links zu den Sprachversionen von futurecoder.io
export const otherVisibleLanguages = [];
// (Upstream: languages.filter((l) => l.code !== language && l.visible))
