# FantaReminder

Una webapp che ti ricorda quando inserire la formazione: notifica sul telefono 2 ore prima
dell'inizio di ogni giornata di Serie A. Nessuna app da installare dagli store,
nessun costo, funziona anche a computer spento.

## Attivazione (una volta sola)

1. Crea su GitHub un repository **pubblico** con branch `main` e carica questi file,
   compresa la cartella `.github`.
2. In **Settings → Pages → Source** scegli **GitHub Actions**, poi in
   **Actions → FantaReminder → Run workflow** avvia senza la prova. L'indirizzo della pagina
   compare nel riepilogo.
3. Apri la pagina **sul telefono**. Su iPhone (iOS 16.4 o successivo) prima tocca
   **Condividi → Aggiungi alla schermata Home** e aprila da lì; su Android usa Chrome.
4. Tocca **Attiva le notifiche**, poi **Copia il codice**.
5. In **Settings → Secrets and variables → Actions → New repository secret** crea `PUSH`
   e incolla il codice. È segreto: non metterlo nei file. Per più telefoni, un codice per riga.
6. **Run workflow** con la prova attiva: deve arrivare la notifica.

## Come funziona

Ogni 3 ore `aggiorna.py` scarica il calendario da fixturedownload.com. Se un promemoria cade
nelle 5 ore successive, il job aspetta l'ora esatta e lo manda. Se l'orario di una giornata
non è ancora noto, arriva un avviso il giovedì prima.

Se un invio fallisce, l'esecuzione risulta fallita in Actions: di solito basta riattivare
le notifiche dalla pagina e aggiornare il secret `PUSH`.

La notifica apre FantaReminder; il pulsante giallo porta a Leghe FC. Su Android passa
da Play Store (tasto **Apri**); su iPhone passa da App Store oppure, seguendo la guida nella pagina, da un
comando di Comandi Rapidi chiamato `LegheFC`.

L'anticipo di 2 ore si cambia in cima ad `aggiorna.py` e in `sito/index.html`.
