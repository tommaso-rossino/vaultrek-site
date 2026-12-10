# Anteprima del sito (solo in casa)

1. Il sito si guarda dal Mac su **http://localhost:8800** e dall'iPhone, sulla stessa rete Wi-Fi del Mac, su **http://192.168.1.208:8800**.
2. Resta acceso da solo: riparte quando il Mac si riavvia o se si blocca. Non è su internet: fuori dal Wi-Fi di casa non si apre.
3. Se l'indirizzo dell'iPhone non risponde, il Mac ha cambiato numero in rete: `bash sito-web/serve.sh` (dopo aver spento l'anteprima) stampa quello nuovo, oppure si legge in Impostazioni di Sistema > Wi-Fi > Dettagli.
4. Per spegnerla: `bash sito-web/tools/install-preview.sh remove`. Per riaccenderla: `bash sito-web/tools/install-preview.sh`.
5. **Nuova sezione "Un giorno di montaggio" (T1537-T1539).** Apri **http://localhost:8800/#day** (iPhone: **http://192.168.1.208:8800/#day**;
   in italiano `/it/#day`, in spagnolo `/es/#day`), oppure scorri la home: viene dopo "The AI proposes" e prima dei prezzi.
   Poi scorri piano, con il dito o la rotellina: la sezione resta ferma e la storia va avanti con lo scroll (19:42 la frase,
   il telefono con 24 clip, le 4 scelte, il reel che riempie lo schermo, CUT. RHYTHM. POST., la fine con il bottone).
   Se torni su, la storia torna indietro. Con "Riduci movimento" attivo (iPhone: Impostazioni > Accessibilità > Movimento)
   vedi la versione calma: 5 blocchi fermi uno sotto l'altro. Foto di tutte le tappe: `sito-web/prove/8-giorno/day-*.png`.
   Se non vedi la sezione nuova, ricarica la pagina (sull'iPhone tieni premuto il tasto ricarica di Safari).
6. Quello che vedi è la cartella `sito-web/` così com'è: ogni modifica ai file si vede ricaricando la pagina. Il pacchetto da pubblicare (`dist/`) è un'altra cosa: vedi `DEPLOY-CLOUDFLARE.md`.
