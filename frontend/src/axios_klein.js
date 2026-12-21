// Ersatz fuer `axios` (Abhängigkeitsabbau §O, 17.11.2026).
//
// Warum es das gibt: `axios` lag mit 191,0 kB Quelltext in 57 Modulen im Bundle und wird an drei
// Stellen aufgerufen -- von denen zwei in dieser Auslieferung toter Code sind:
//
//   src/book/store.js:239   axios.get(pagesUrl)            lebt: holt pages.json beim Start
//   src/Feedback.js         axios.post(sentry.io/...)       tot: ohne DSN gibt es kein Ereignis,
//                                                           und `connect-src 'self'` verbietet es
//   src/book/store.js:312   axios.request(databaseURL/...)  tot: haengt an firebase.auth()
//                                                           .currentUser, und Firebase ist aus
//
// Fuer einen `GET` auf die eigene Herkunft ist `fetch` genug. Nachgebaut ist darum nur, was diese
// drei Aufrufstellen wirklich benutzen, und zwar mit demselben Verhalten an den beiden Stellen,
// auf die sich der Aufrufer stuetzt:
//
//   * das Ergebnis traegt `data` (store.js liest `response.data`),
//   * ein Status ausserhalb 2xx **wirft**, so wie axios es tut. Daran haengt mehr als Kosmetik:
//     `pRetry(..., {retries: 3})` wiederholt nur, wenn geworfen wird. `fetch` allein liefert eine
//     abgelehnte Antwort als erfuellt zurueck, und ein 502 waere stillschweigend eine leere Seite.
//
// `axios.get` wird in `store.js` **losgeloest** uebergeben (`wrapAsync(axios.get, …)`), darum sind
// das hier freie Funktionen und keine Methoden, die `this` brauchen.
const fehler = (antwort, url) => {
  const e = new Error(`[EiDL] ${antwort.status} ${antwort.statusText} fuer ${url}`);
  e.response = {status: antwort.status, statusText: antwort.statusText};
  return e;
};

const auswerten = async (antwort, url) => {
  if (!antwort.ok) {
    throw fehler(antwort, url);
  }
  const text = await antwort.text();
  const typ = antwort.headers.get("content-type") || "";
  let data = text;
  if (typ.includes("json") || url.endsWith(".json") || url.endsWith(".load_by_url")) {
    try {
      data = JSON.parse(text);
    } catch (e) {
      data = text;
    }
  }
  return {data, status: antwort.status, headers: antwort.headers};
};

export const get = async (url, config = {}) => {
  const antwort = await fetch(url, {method: "GET", headers: config.headers});
  return auswerten(antwort, url);
};

export const post = async (url, data, config = {}) => {
  const antwort = await fetch(url, {
    method: "POST",
    headers: {"Content-Type": "application/json", ...(config.headers || {})},
    body: typeof data === "string" ? data : JSON.stringify(data),
  });
  return auswerten(antwort, url);
};

export const request = async ({url, method = "GET", params, data, headers}) => {
  const ziel = params ? `${url}?${new URLSearchParams(params)}` : url;
  const antwort = await fetch(ziel, {
    method: method.toUpperCase(),
    headers: data ? {"Content-Type": "application/json", ...(headers || {})} : headers,
    body: data === undefined ? undefined : JSON.stringify(data),
  });
  return auswerten(antwort, ziel);
};

const axios = {get, post, request};
export default axios;
