
export default {
  container: {
    minWidth: 'min(500px, 100%)',  // war '500px': auf dem Telefon 500 px Inhalt in einem 184 px breiten Kasten (22.11.2026)
    minHeight: '300px',
    maxWidth: '100%', // Fill parent before overflowing
    maxHeight: '100%', // Fill parent before overflowing
    borderRadius: '5px',
    overflow: 'auto',
    cursor: 'text',
    background: 'rgb(39, 40, 34)',
    backgroundSize: 'cover'
  },
  content: {
    padding: '20px',
    height: '100%',
    fontSize: '0.9375rem',  // 15 px bei der Vorgabe (Prüfung gegen Modern Web Guidance)
    color: '#FFFFFF',
    fontFamily: 'monospace'
  },
  inputArea: {
    display: 'inline-block',
    width: 'calc(100% - 2.5em)'
  },
  promptLabel: {
    // paddingTop: '3px',
    // color: '#EE9C34'
  },
  input: {
    border: '0',
    padding: '0',
    margin: '0',
    marginBottom: '2em',
    width: '100%',
    background: 'transparent',
    fontSize: '0.9375rem',  // 15 px bei der Vorgabe (Prüfung gegen Modern Web Guidance)
    color: '#FFFFFF',
    fontFamily: 'monospace'
    // EiDL (18.11.2026, zweite Runde): Hier stand `outline: 'none'` mit dem Kommentar „Fix for
    // outline showing up on some browsers". Der Umriss *ist* die Fokusanzeige, und sie hier zu
    // entfernen hiess, dass eine Person, die mit der Tastatur bedient, nach dem Tabulatorsprung
    // in die Konsole nichts sieht (WCAG 2.4.7). Der Ring steht jetzt in `css/main.scss` unter
    // `.terminal input:focus` -- dort laesst er sich auch gestalten, was eine Inline-Angabe
    // nicht tut.
  }
}
