# FantaReminder

Una webapp che ti ricorda quando inserire la formazione.

Notifica sul cellulare 2 ore prima dell'inizio di ogni giornata di Serie A.
Gira gratis su GitHub, anche a computer spento.

## Attivazione (una volta sola)

1. **Cellulare**: installa l'app **ntfy** (App Store / Play Store), consenti le notifiche,
   tocca **+** e iscriviti al tuo canale segreto. Chi conosce il nome del canale può
   leggerlo e scriverci: non pubblicarlo.
2. **GitHub**: crea un repository **pubblico** con branch `main`.
3. In **Settings → Secrets and variables → Actions → New repository secret** crea
   `NTFY_TOPIC` con il nome del canale.
4. In **Settings → Pages → Source** scegli **GitHub Actions**.
5. Carica questi file, compresa la cartella `.github`.
6. In **Actions → FantaReminder → Run workflow** lascia attiva la prova:
   deve arrivare la notifica. L'indirizzo della pagina compare nel riepilogo dell'esecuzione.

## Come funziona

Quattro volte al giorno `aggiorna.py` scarica il calendario da fixturedownload.com e affida a
ntfy le notifiche dei 3 giorni successivi, che partono all'ora esatta. Se un orario cambia,
la notifica viene spostata. Se l'orario non è ancora noto, arriva un avviso il giovedì prima.

Anticipo e link aperto dalla notifica si cambiano in cima ad `aggiorna.py`
(e in `sito/index.html` per la pagina).
