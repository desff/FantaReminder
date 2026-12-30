"""FantaReminder: calendario di Serie A e notifiche per la formazione.

Uso:  python aggiorna.py          aggiorna sito/calendario.json
      python aggiorna.py --invia  aspetta l'ora giusta e manda il promemoria
      python aggiorna.py --prova  manda subito una notifica di prova
La variabile d'ambiente PUSH contiene i codici copiati dalla pagina, uno per riga.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ANTICIPO = timedelta(hours=2)
LINK_FORMAZIONE = "https://leghe.fantacalcio.it/"
CALENDARIO = "https://fixturedownload.com/feed/json/serie-a-{anno}"
ATTESA_MASSIMA = timedelta(hours=5)  # un job di GitHub dura al massimo 6 ore
FILE = Path(__file__).parent / "sito" / "calendario.json"
INVIATI = Path(__file__).parent / "inviati.json"
ROMA = ZoneInfo("Europe/Rome")
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


def scarica(url):
    req = urllib.request.Request(url, headers={"User-Agent": "FantaReminder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def leggi_giornate(partite):
    """Per ogni giornata: ora della prima partita e se l'orario è ufficiale."""
    per_giornata = {}
    for p in partite:
        quando = datetime.strptime(p["DateUtc"], "%Y-%m-%d %H:%M:%SZ").replace(tzinfo=timezone.utc)
        per_giornata.setdefault(p["RoundNumber"], []).append((quando, p["HomeTeam"], p["AwayTeam"]))

    giornate = []
    for numero, gare in sorted(per_giornata.items()):
        gare.sort()
        # Ignora recuperi e anticipi giocati in un'altra settimana.
        centro = gare[len(gare) // 2][0]
        gare = [g for g in gare if abs(g[0] - centro) <= timedelta(days=4)]
        # Nel feed la mezzanotte UTC significa "orario non ancora deciso".
        decise = [g for g in gare if (g[0].hour, g[0].minute) != (0, 0)]
        inizio, casa, ospite = (decise or gare)[0]
        giornate.append({
            "giornata": numero,
            "inizio": inizio.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "partita": f"{casa} - {ospite}",
            "confermata": len(decise) == len(gare),
        })
    return giornate


def prossimo_promemoria(giornate, adesso, inviati):
    """Primo promemoria da mandare: (ora di invio, chiave, titolo, testo, scadenza)."""
    for g in giornate:
        n = g["giornata"]
        inizio = datetime.fromisoformat(g["inizio"].replace("Z", "+00:00"))
        if g["confermata"]:
            invio, scadenza = inizio - ANTICIPO, inizio
            locale = inizio.astimezone(ROMA)
            titolo = "Inserisci la formazione!"
            testo = (f"La {n}ª giornata inizia {GIORNI[locale.weekday()]} "
                     f"alle {locale:%H:%M} con {g['partita']}.")
        else:
            # Orari ancora mancanti: avviso prudente il giovedì prima.
            invio, scadenza = inizio - timedelta(hours=60), inizio
            titolo = f"{n}ª giornata: orario da controllare"
            testo = "Non conosco ancora l'orario di inizio: controlla e inserisci la formazione."
        chiave = f"{n} {g['inizio']}"
        if adesso < scadenza and chiave not in inviati:
            return invio, chiave, titolo, testo, scadenza
    return None


def manda(titolo, testo, durata=7200):
    """Manda la notifica a tutti i telefoni. Restituisce (riusciti, falliti)."""
    from pywebpush import WebPushException, webpush

    messaggio = json.dumps({"titolo": titolo, "testo": testo, "link": LINK_FORMAZIONE})
    proprietario = os.environ.get("GITHUB_REPOSITORY_OWNER", "example").lower()
    riusciti = falliti = 0
    for riga in os.environ["PUSH"].splitlines():
        if not riga.strip():
            continue
        try:
            codice = json.loads(riga)
            webpush(codice["iscrizione"], messaggio, vapid_private_key=codice["chiave"],
                    vapid_claims={"sub": f"https://{proprietario}.github.io"},
                    ttl=max(60, int(durata)), headers={"Urgency": "high"}, timeout=30)
            riusciti += 1
        except (WebPushException, OSError, ValueError, KeyError) as e:
            falliti += 1
            stato = getattr(getattr(e, "response", None), "status_code", None)
            # Non stampare l'errore completo: i log del repository sono pubblici.
            print(f"::error::Invio fallito ({type(e).__name__}, stato {stato}). "
                  "Se è 404 o 410 riattiva le notifiche dalla pagina e aggiorna il secret PUSH.")
    return riusciti, falliti


def invia():
    giornate = json.loads(FILE.read_text(encoding="utf-8"))["giornate"]
    inviati = json.loads(INVIATI.read_text(encoding="utf-8")) if INVIATI.exists() else []
    adesso = datetime.now(timezone.utc)
    p = prossimo_promemoria(giornate, adesso, inviati)
    if not p or p[0] - adesso > ATTESA_MASSIMA:
        print("Nessun promemoria nelle prossime ore.")
        return
    invio, chiave, titolo, testo, scadenza = p
    print(f"Promemoria alle {invio.astimezone(ROMA):%d/%m %H:%M}", flush=True)
    while (manca := (invio - datetime.now(timezone.utc)).total_seconds()) > 0:
        time.sleep(min(manca, 60))
    riusciti, falliti = manda(titolo, testo, (scadenza - datetime.now(timezone.utc)).total_seconds())
    if riusciti:
        INVIATI.write_text(json.dumps((inviati + [chiave])[-10:]), encoding="utf-8")
    if falliti or not riusciti:
        sys.exit(1)


def aggiorna():
    adesso = datetime.now(timezone.utc)
    anno = adesso.year if adesso.month >= 7 else adesso.year - 1
    try:
        giornate = leggi_giornate(scarica(CALENDARIO.format(anno=anno)))
    except urllib.error.HTTPError as e:
        if e.code == 404 and adesso.month in (7, 8):
            giornate = []  # nuovo calendario non ancora pubblicato
        else:
            raise
    if not giornate and adesso.month not in (7, 8):
        sys.exit("Il calendario scaricato è vuoto.")

    FILE.write_text(json.dumps({"aggiornato": f"{adesso:%Y-%m-%d}", "giornate": giornate},
                               ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    if "--invia" not in sys.argv and "--prova" not in sys.argv:
        aggiorna()
    elif not os.environ.get("PUSH", "").strip():
        print("::warning::Manca il secret PUSH: attiva le notifiche dalla pagina.")
        sys.exit(1 if "--prova" in sys.argv else 0)
    elif "--prova" in sys.argv:
        _, falliti = manda("FantaReminder funziona!",
                           "Riceverai qui il promemoria 2 ore prima di ogni giornata.")
        sys.exit(1 if falliti else 0)
    else:
        invia()


if __name__ == "__main__":
    main()
