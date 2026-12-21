#!/usr/bin/env python3
"""Meldet die Adressen der Sitemap an IndexNow (Bing, Yandex, Seznam, Naver teilen sich die Meldung).

    python3 deploy/indexnow.py            # zeigt, was gemeldet wuerde, und sendet nichts
    python3 deploy/indexnow.py --senden   # meldet wirklich

WARUM (23.11.2026, erstes SEO-Audit, Befund 22): ohne Meldung erfahren diese Suchmaschinen von neuen
oder geaenderten Seiten erst beim naechsten eigenen Besuch. Google nimmt an IndexNow nicht teil.

WAS ES NICHT TUT: es laeuft nicht im Deploy mit. Eine Meldung schickt Adressen an einen fremden
Dienst, und das ist eine Entscheidung je Mal -- nach der Freigabe einmal, danach nach einem Deploy,
der Inhalt aendert. Solange `STAGING=1` in `deploy/site.env` steht, bricht es ab: eine Seite mit
noindex anzumelden waere ein Widerspruch.

Gelesen wird die Sitemap von der LIVE-Seite, nicht aus `dist/`: gemeldet werden soll, was dort steht.
Die Kennung (`INDEXNOW_KEY` in `deploy/site.env`) muss live unter `/<kennung>.txt` liegen; das wird
vorher geprueft.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent


def lies_env():
    werte = {}
    for zeile in (HIER / "site.env").read_text(encoding="utf-8").splitlines():
        if "=" in zeile and not zeile.lstrip().startswith("#"):
            k, v = zeile.split("=", 1)
            werte[k.strip()] = v.strip()
    return werte


def hole(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "eidl-indexnow"}), timeout=20) as a:
        return a.read().decode("utf-8")


def main():
    env = lies_env()
    if env.get("STAGING") == "1":
        sys.exit("indexnow.py: STAGING=1 in deploy/site.env -- die Seite ist gesperrt, es gibt nichts zu melden.")
    herkunft = env["SITE_ORIGIN"].rstrip("/")
    kennung = env.get("INDEXNOW_KEY", "")
    if not re.fullmatch(r"[0-9a-f]{32}", kennung):
        sys.exit("indexnow.py: INDEXNOW_KEY fehlt in deploy/site.env oder hat nicht 32 Hexziffern.")
    if hole(f"{herkunft}/{kennung}.txt").strip() != kennung:
        sys.exit(f"indexnow.py: {herkunft}/{kennung}.txt traegt nicht die Kennung -- erst ausliefern.")
    adressen = re.findall(r"<loc>([^<]+)</loc>", hole(f"{herkunft}/sitemap.xml"))
    if not adressen:
        sys.exit("indexnow.py: die Sitemap nennt keine Adressen.")
    nutzlast = {"host": herkunft.split("://", 1)[1], "key": kennung,
                "keyLocation": f"{herkunft}/{kennung}.txt", "urlList": adressen}
    if "--senden" not in sys.argv:
        print(f"indexnow.py: wuerde {len(adressen)} Adressen melden (Probelauf, nichts gesendet):")
        print("\n".join(f"  {a}" for a in adressen))
        return
    anfrage = urllib.request.Request("https://api.indexnow.org/indexnow", data=json.dumps(nutzlast).encode(),
                                     headers={"Content-Type": "application/json; charset=utf-8",
                                              "User-Agent": "eidl-indexnow"})
    with urllib.request.urlopen(anfrage, timeout=30) as a:
        print(f"indexnow.py: {len(adressen)} Adressen gemeldet, Antwort {a.status}")


if __name__ == "__main__":
    main()
