import React from 'react';
import "./css/toc.scss"
import chapters from "./chapters.json"
import {bookState} from "./book/store";
import terms from "./terms.json"
import navigation from "./navigation.json"
import Fusszeile from "./Fusszeile";
import _ from "lodash"

// Laufende Nummer ueber alle Kapitel hinweg (siehe `start` unten).
let lfd = 0;

export const TableOfContents = () => {
  const current = bookState.user.pageSlug;
  // `bg-dark` ist am 18.11.2026 entfallen: Bootstrap setzt damit #343a40 mit `!important`, und
  // diese Seite war die einzige dunkle des ganzen Angebots -- geerbt vom Upstream, hier nie
  // entschieden. Die Flaeche kommt jetzt aus `css/toc.scss` und damit aus denselben Token wie
  // alles andere.
  //
  // Bootstraps Raster (`container` > `row` > `col-md-9`) ist am selben Tag entfallen, und zwar
  // aus demselben Grund wie die Farbe: es war das vierte Layout in einem Angebot mit vier Seiten.
  // Die statischen Seiten liefen in einer zentrierten Spalte von 42rem, diese hier in einem
  // Container bis 1140 px mit einer Neunerspalte darin -- gleiche Farbe, gleiche Schrift, und
  // trotzdem sofort als andere Seite zu erkennen. Jetzt traegt `.toc-spalte` dieselbe
  // Zeilenlaenge wie ueberall (`--mass` aus `css/_marke.scss`).
  return (
    <div className="backend toc">
      <div className="toc-header">
        <div className="toc-spalte">
          <h1><img src={`${process.env.PUBLIC_URL}/eidl-code-logo.svg`} alt="" width={56} height={56}
               style={{verticalAlign: "middle", marginRight: "0.4em"}}/>EiDL interaktiv</h1>
          <div dangerouslySetInnerHTML={{__html: terms.toc_instructions}}/>
          {/* Der Weg ins Skript. Er steht hier oben und nicht nur in der Fusszeile, weil das
            * Verzeichnis die Seite ist, auf der jemand sucht, wo etwas herkommt -- und weil die
            * Aufgabentexte selbst bisher nur *Prosa* nennen („Kapitel 11, Aktivierungsfunktionen")
            * und keinen Link. Steht in `navigation.json` keine Adresse, steht hier nichts: ein
            * toter Link ins Skript versagt genau dann, wenn jemand nachschlagen will. */}
          {navigation.skript &&
            <p className="toc-skript">
              <a href={navigation.skript}>{navigation.skript_titel} →</a>
            </p>}
        </div>
      </div>

      <main className="toc-spalte toc-container">
        <div className="toc-section">
          <h1 id="toc-toc">
            {terms.table_of_contents}
          </h1>
          {/* Gliederung, neu am 18.11.2026.
            *
            * Vorher: zwei Ebenen, Kapitel und Seiten -- und gemessen hat **jedes der zwoelf
            * Kapitel genau eine Seite, die genauso heisst wie das Kapitel**. Das waren
            * 24 Zeilen fuer 12 Ziele, und die zweite Ebene trug null Information. Dafuer
            * fehlte alles, was eine Studierende hier eigentlich sucht: wie viel hinter einer
            * Seite steckt und wie weit sie ist. Beides liegt zur Laufzeit bereit
            * (`bookState.pages[…].step_names`, `bookState.user.pagesProgress[…]`) und wurde
            * nur nie gezeigt.
            *
            * Die Kapitelueberschrift steht jetzt nur noch da, wo sie etwas sagt: wenn ein
            * Kapitel mehrere Seiten hat oder anders heisst als seine einzige Seite. So bleibt
            * die Ansicht fuer jede kuenftige Gliederung richtig und druckt fuer die heutige
            * keine Dopplung. */}
          <ol className="toc-ol">
            {/* Die Einfuehrung traegt keine Nummer, die Kapitel zaehlen ab 0 wie ihre Aufgaben
              * (0.1 bis 10.6). Bis zum 27.11.2026 stand vor „Vektoren“ eine 2 und vor den
              * GANs eine 12 (zweites SEO-Audit, I-3). */}
            {(() => { lfd = -2; return null; })()}
            {chapters.map((chapter, ci) => {
              const eigenerTitel = chapter.pages.length !== 1
                || chapter.pages[0].title !== chapter.title;
              // Jedes Kapitel hat seine eigene <ol>, also faengt die Nummer wieder bei 1 an --
              // zwoelf Mal „1." ist keine Gliederung. `start` zaehlt ueber die Kapitel weiter;
              // das ist genau wofuer es da ist, und es laesst das Markup richtig.
              const beginn = lfd + 1;
              lfd += chapter.pages.length;
              return <li key={chapter.slug || ci}>
                {eigenerTitel && <h2>{chapter.title}</h2>}
                <ol className={ci === 0 ? "toc-seiten toc-ohne-nummer" : "toc-seiten"} start={beginn}>
                  {chapter.pages.map(page => {
                    const istAktuell = page.slug === current;
                    // Der Stand kommt aus dem Browser und fehlt, solange `pages.json` nicht
                    // geladen ist -- dann zeigt die Zeile eben nur den Titel.
                    const daten = (bookState.pages || {})[page.slug];
                    // Der Schlusstext einer Seite ist kein Aufgabe: ohne ihn stand „0 von 17“, wo
                    // das Kapitel 16 Aufgaben hat (27.11.2026, zweites SEO-Audit, I-3).
                    const namen = (daten?.step_names || []).filter((n) => n !== "final_text");
                    const stand = bookState.user?.pagesProgress?.[page.slug]?.step_name;
                    const i = namen.indexOf(stand);
                    // `indexOf` gibt -1, wenn der gespeicherte Schritt nicht in der Liste
                    // steht -- das ist der Fall „alles geschafft", nicht ein Fehler.
                    const fertig = namen.length > 0 && i < 0;
                    const geschafft = fertig ? namen.length : Math.max(i, 0);
                    return <li key={page.slug} className={istAktuell ? "toc-aktuell" : ""}>
                      <a href={"#" + page.slug}
                        // Kann aus Markdown erzeugtes HTML enthalten
                         dangerouslySetInnerHTML={{__html: page.title}}/>
                      {namen.length > 0 &&
                        <span className="toc-stand">
                          {fertig ? terms.toc_done
                            : _.template(namen.length === 1 ? terms.toc_steps_one : terms.toc_steps)(
                                {done: geschafft, total: namen.length})}
                        </span>}
                      {istAktuell && <span className="toc-hier">{terms.current_page}</span>}
                    </li>;
                  })}
                </ol>
              </li>;
            })}
          </ol>
        </div>
        {/* Hier standen Impressum und Datenschutz als handgeschriebenes Paar -- und das war das
          * einzige Paar im ganzen Angebot, das die beiden ueberhaupt zusammen nannte. Jetzt
          * dieselbe Zeile wie auf jeder anderen Seite, aus `navigation.json`. */}
        <Fusszeile aktuell="/eidl/#toc"/>
      </main>
    </div>
  );
};
