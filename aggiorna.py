"""FantaReminder: scarica il calendario di Serie A e programma su ntfy le notifiche.

Uso:  python aggiorna.py          aggiorna calendario e programma i promemoria
      python aggiorna.py --prova  manda subito una notifica di prova
Il nome del canale ntfy va nella variabile d'ambiente NTFY_TOPIC.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ANTICIPO = timedelta(hours=2)
LINK_FORMAZIONE = "https://leghe.fantacalcio.it/"
CALENDARIO = "https://fixturedownload.com/feed/json/serie-a-{anno}"
NTFY = "https://ntfy.sh"
FILE = Path(__file__).parent / "sito" / "calendario.json"
ROMA = ZoneInfo("Europe/Rome")
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


def richiesta(url, dati=None, metodo=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(dati).encode() if dati is not None else None,
        method=metodo,
        headers={"User-Agent": "FantaReminder", "Content-Type": "application/json"},
    )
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


def programma(topic, giornate, adesso):
    """Programma le notifiche dei prossimi 3 giorni (il massimo di ntfy).

    Lo stesso sequence_id sostituisce il messaggio già programmato: si può
    rilanciare quante volte si vuole senza ricevere doppioni.
    """
    for g in giornate:
        n = g["giornata"]
        inizio = datetime.fromisoformat(g["inizio"].replace("Z", "+00:00"))
        if g["confermata"]:
            invio = inizio - ANTICIPO
            locale = inizio.astimezone(ROMA)
            titolo = "FantaReminder: inserisci la formazione!"
            testo = (f"La {n}ª giornata inizia {GIORNI[locale.weekday()]} "
                     f"alle {locale:%H:%M} con {g['partita']}.")
        else:
            # Orari ancora mancanti: avviso prudente il giovedì prima.
            invio = inizio - timedelta(hours=60)
            titolo = f"FantaReminder: orario della {n}ª giornata da controllare"
            testo = "Non conosco ancora l'orario di inizio: controlla e inserisci la formazione."

        if timedelta(minutes=1) < invio - adesso < timedelta(hours=71):
            richiesta(NTFY, {
                "topic": topic, "title": titolo, "message": testo, "priority": 5,
                "click": LINK_FORMAZIONE, "delay": str(int(invio.timestamp())),
                "sequence_id": f"giornata-{n}",
            })
            print(f"Giornata {n}: notifica programmata per {invio.astimezone(ROMA):%d/%m %H:%M}")


def main():
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        sys.exit("Manca NTFY_TOPIC (il nome del canale ntfy).")

    if "--prova" in sys.argv:
        richiesta(NTFY, {"topic": topic, "title": "FantaReminder funziona!", "priority": 5,
                         "message": "Riceverai qui il promemoria 2 ore prima di ogni giornata.",
                         "click": LINK_FORMAZIONE})
        print("Notifica di prova inviata.")
        return

    adesso = datetime.now(timezone.utc)
    anno = adesso.year if adesso.month >= 7 else adesso.year - 1
    try:
        giornate = leggi_giornate(richiesta(CALENDARIO.format(anno=anno)))
    except urllib.error.HTTPError as e:
        if e.code == 404 and adesso.month in (7, 8):
            giornate = []  # nuovo calendario non ancora pubblicato
        else:
            raise
    if not giornate and adesso.month not in (7, 8):
        sys.exit("Il calendario scaricato è vuoto.")

    FILE.write_text(json.dumps({"aggiornato": f"{adesso:%Y-%m-%d}", "giornate": giornate},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    programma(topic, giornate, adesso)


if __name__ == "__main__":
    main()
