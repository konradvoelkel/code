// Ein Symbol zeichnen -- dieselbe Ausgabe wie `@fortawesome/react-fontawesome`, ohne die
// Bibliothek (18.11.2026, Verschlankung Stufe 1).
//
// WAS HIER WEGFAELLT, gemessen am ausgelieferten Buendel vom zwanzigsten Deploy:
//   * 180 784 Byte Quelltext in drei Paketen (`fontawesome-svg-core` allein 153 635),
//   * ein `<style>` von 33 233 Byte, das die Bibliothek zur Laufzeit in den Kopf legt --
//     mehr CSS, als das ganze eigene Blatt der Seite hat (31 801 Byte),
//   * drei Pakete in der Lieferkette.
// Dafuer: 6 938 Byte Pfaddaten (`symbole.js`, erzeugt) und diese Datei.
//
// DIE AUSGABE IST ABGEMESSEN, nicht nachempfunden. Gegen die laufende Seite gelesen hat die
// Bibliothek genau das hier erzeugt:
//
//   <svg data-prefix="fas" data-icon="bars" class="svg-inline--fa fa-bars fa-lg"
//        role="img" viewBox="0 0 448 512" aria-hidden="true">
//     <path fill="currentColor" d="…"></path></svg>
//
// und dazu diese Regeln (ebenfalls aus dem eingespritzten Blatt herausgelesen, nicht erinnert):
//
//   .svg-inline--fa { box-sizing: content-box; display: inline-block; height: 1em;
//                     overflow: visible; vertical-align: -0.125em; width: 1.25em }
//   .svg-inline--fa.fa-lg { font-size: 1.25em; line-height: .05em; vertical-align: -0.2em }
//
// Sie stehen jetzt in `src/css/main.scss`. `width: 1.25em` bei `height: 1em` ist Absicht der
// Bibliothek und nicht das Seitenverhaeltnis der viewBox: FontAwesome 7 gibt jedem Symbol
// dieselbe Breite, damit Symbole in einer Reihe untereinander stehen. Der Pfad wird darin
// zentriert (`preserveAspectRatio` steht auf seinem Standardwert), also nichts verzerrt.
//
// `data-prefix` und `data-icon` traegt niemand aus, und `fa-<name>` wird von keiner Regel
// angesprochen -- sie bleiben trotzdem, weil der Bildvergleich vorher/nachher nur etwas wert
// ist, wenn er genau dieselbe Seite vergleicht. Wer sie spaeter wegnimmt, nimmt zuerst die
// Messung dazu auf.
//
// Der Name heisst weiter `FontAwesomeIcon`: so bleiben die 15 Aufrufstellen unveraendert, und
// der Unterschied steht an einer Stelle statt an fuenfzehn.
export function FontAwesomeIcon({icon, size, className}) {
  if (!icon || !icon.d) {
    throw new Error("Symbol: unbekanntes Zeichen -- steht es in der Liste SYMBOLE von " +
      "scripts/erzeuge_symbole.py?");
  }
  const klassen = ["svg-inline--fa", `fa-${icon.name}`];
  if (size) klassen.push(`fa-${size}`);
  if (className) klassen.push(className);
  return (
    <svg
      data-prefix="fas"
      data-icon={icon.name}
      className={klassen.join(" ")}
      role="img"
      viewBox={`0 0 ${icon.b} ${icon.h}`}
      aria-hidden="true"
    >
      <path fill="currentColor" d={icon.d}/>
    </svg>
  );
}

export default FontAwesomeIcon;
