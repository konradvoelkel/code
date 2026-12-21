// `_.template` ohne lodash (18.11.2026, Verschlankung Stufe 1).
//
// WARUM: `lodash/template` ist mit 10 936 Byte das groesste der 227 lodash-Module im Buendel und
// zieht ueber `_baseClone`, `escape` und Geschwister den halben Rest nach. Gebraucht wird davon
// an acht Stellen genau **eine** Faehigkeit: `${name}` in einem Oberflaechentext durch einen
// Wert ersetzen.
//
// Gemessen, nicht angenommen: alle acht Vorlagen in `translations/ui_de.json` benutzen
// ausschliesslich `${name}` -- keine `<% ... %>`-Logik, keine `<%= %>`-Maskierung, kein
// `<%- %>`. Die Datei enthaelt kein einziges `<%`. `tests/test_vorlage.py` prueft genau das,
// damit eine neunte Vorlage mit Logik nicht still falsch gerendert wird.
//
// Unterschiede zu lodash, beide bewusst:
//   * Ein fehlender Name wirft, statt „undefined" einzusetzen. lodash wirft dort einen
//     ReferenceError; still falscher Text waere das Schlechtere von beidem.
//   * Es wird **nicht** maskiert, genau wie `${...}` bei lodash: die acht Texte landen teils in
//     Markdown, teils als Text, und das war vorher auch so.
const PLATZ = /\$\{\s*(\w+)\s*\}/g;

export function vorlage(text) {
  if (typeof text !== "string") {
    throw new Error(`vorlage: keine Zeichenkette, sondern ${typeof text}`);
  }
  if (text.includes("<%")) {
    throw new Error("vorlage: diese Vorlage benutzt `<% %>`-Logik, die hier absichtlich fehlt. " +
      "Entweder den Text auf `${name}` umschreiben oder lodash/template zurueckholen.");
  }
  return (daten = {}) => text.replace(PLATZ, (_ganz, name) => {
    if (!(name in daten)) {
      throw new ReferenceError(`vorlage: "${name}" ist nicht definiert`);
    }
    return String(daten[name]);
  });
}

export default vorlage;
