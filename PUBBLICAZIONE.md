# Pubblicare il sito: checklist per Tommaso (T1627, 21/11/2026)

Stesse voci della sezione "Pubblicare il sito" di `app/DA-DECIDERE.md`. **Niente di quello che c'è qui è stato lanciato**: nessun account creato, nessun acquisto, nessuna pubblicazione. I comandi si lanciano dal Terminale, dalla cartella `/Users/Shared/App-Montaggio`. Dove c'è scritto "dev" i comandi li lancia chi sviluppa (o tu, copiandoli uguali).
Costi: dominio e server **da verificare sul sito del fornitore**; Cloudflare Pages piano Free 0 $ per un sito statico (`ricerca/studio-web/hosting.md`, con due punti non verificati: banda e uso commerciale del piano Free).

## 0. Prima di tutto: due risposte
- [ ] Il dominio scelto: `__________`
- [ ] La lista d'attesa: **"modulo spento"** (consigliato ora) oppure **"server pubblico"** (punto 3).

## 1. Dominio e DNS (chi: Tommaso)
- [ ] Compra il dominio da un registrar a tua scelta, intestato a te o all'azienda, con verifica in due passaggi. Se non lo fai: il sito resta solo sull'indirizzo di prova `vaultrek-site.pages.dev`.
- [ ] Nel pannello Cloudflare: "Add a domain", piano **Free**. Se il dominio ha già dei record (per esempio la posta di Resend), copiali prima.
- [ ] Dal registrar sostituisci i nameserver con i due che Cloudflare ti mostra. Può volerci qualche ora. Aspetta "Active" in Cloudflare.

## 2. Cloudflare Pages: caricamento diretto (chi: dev prepara, Tommaso carica)
- [ ] Account Cloudflare (gratis) con verifica in due passaggi; codici di recupero fuori dal Mac.
- [ ] Dev: prepara la cartella `dist` con il dominio vero. `SITE_URL` e `SITE_INDEXABLE` (ticket SEO T1626, spiegati in `sito-web/SEO.md`) si scrivono **solo qui**, non in Cloudflare:
  ```
  SITE_URL=https://tuodominio.com SITE_INDEXABLE=true python3 -I sito-web/tools/pack.py
  SITE_URL=https://tuodominio.com SITE_INDEXABLE=true node sito-web/scripts/check-seo.mjs
  bash sito-web/tools/check-links.sh
  ```
  Attesi: `links: 0 broken`, `check-seo OK`, `0 broken` nei link. Se vuoi caricare **prima della revisione legale** (punto 5) usa `SITE_INDEXABLE=false` in tutti e due i comandi di `pack.py` e `check-seo.mjs`: il sito resta chiuso a Google.
- [ ] Cloudflare: "Workers & Pages" > "Create" > "Pages" > "Upload assets". Nome del progetto `vaultrek-site`. Trascina la cartella `sito-web/dist` e premi "Deploy". Nessun comando di build, nessun repository.
- [ ] Apri `https://vaultrek-site.pages.dev/` da iPhone e fai i controlli del punto 6.
- [ ] "Custom domains": aggiungi `tuodominio.com` e `www.tuodominio.com`; poi "Rules" > "Redirect Rules" da `www` al dominio senza `www`.
- [ ] Gli indirizzi senza `.html`: se Cloudflare porta `/privacy.html` a `/privacy`, il dev rifà il pacchetto aggiungendo `--clean-urls` a `pack.py` (`python3 -I sito-web/tools/pack.py --clean-urls`, con le stesse due variabili) e carica di nuovo.
- Per aggiornare il sito dopo: rifai `pack.py`, poi "Create deployment" nello stesso progetto.
- Se non lo fai: il sito non è online, o resta chiuso a Google.

## 3. Lista d'attesa e server (chi: Tommaso decide, dev esegue)
Il modulo "Get early access" **non è nel sito**: T1478 è sospeso perché aspetta la scelta A/B/C sul mockup `design/sito-waitlist` (T1468). Il server (T1469, `backend/WAITLIST.md`) e le 15 pagine di conferma (T1479, `sito-web/tools/build-waitlist.py`) sono pronti, ma il server oggi gira solo in rete locale.
**Strada consigliata: modulo spento.**
- [ ] Il pulsante resta "Coming soon" (finché `sito-web/js/config.js` ha `DOWNLOAD_URL` vuoto). Nessun server da fare ora.
- [ ] Decidi dove arriva la posta di `support@tuodominio.com` (compare nel testo di Support): da decidere, non è nelle schede.
- Se non lo fai: il sito mostra un indirizzo mail che non risponde.

**Strada alternativa: server pubblico** (account e costo al mese: da verificare sul sito del fornitore; ricerca `ricerca/backend-fornitori.md`, passi `backend/dev-server/deploy/RUNBOOK.md`):
- [ ] Scegli il fornitore (un servizio che esegue Docker con un disco che resta e una sola copia) e crea l'account.
- [ ] Dev: costruisce l'immagine e imposta le variabili (`PUBLIC_URL`, `JWT_SECRET`, `SITE_URL`, `SITE_ORIGIN` in `backend/dev-server/deploy/ENV.md`):
  ```
  cd backend
  docker build -f dev-server/deploy/Dockerfile -t vaultrek-server:site .
  curl -s https://api.tuodominio.com/v1/health
  ```
  L'ultimo comando deve rispondere `"ok":true`.
- [ ] Tommaso: scegli A/B/C del mockup `design/sito-waitlist`, poi il dev riapre T1478 (modulo nel sito).
- Se non lo fai: il modulo non può salvare nessun indirizzo.

## 4. Mail di sistema Resend (chi: Tommaso)
Servono solo con il server pubblico. Passi nella voce "Mail di sistema: account Resend, DNS e chiave (T970)" di `app/DA-DECIDERE.md` e in `backend/dev-server/deploy/RUNBOOK.md`, sezione 6 (SPF, DKIM, DMARC): non si ripetono qui. Prova di consegna: `release/mail-delivery-test.md`.
- [ ] Dominio `mail.tuodominio.com`, account Resend, record DNS, chiave "solo invio" (mai in chat).
- Se non lo fai: reset password e conferme della lista d'attesa non partono.

## 5. Pagine legali (chi: Tommaso con l'avvocato)
- [ ] Privacy e Terms sono bozze per l'avvocato (T829, T1485): nelle pagine pronte ci sono ancora i segni `[TO BE CONFIRMED]` (62 in Privacy, 90 in Terms, contati l'08/12 dopo T1501), visibili a chi apre il link. Consiglio: dominio vero aperto a Google **dopo** la revisione.
- [ ] Dopo la revisione: il testo corretto va in `legale/privacy-policy.md` e `legale/terms-of-use.md`, poi il dev lancia:
  ```
  python3 -I sito-web/tools/build-legal.py
  python3 -I sito-web/tools/build-lang.py
  bash sito-web/tools/check-links.sh
  ```
  e rifà `pack.py` (punto 2) con `SITE_INDEXABLE=true`.
- [ ] **Prima di caricare** (T1520), dev: `python3 -I sito-web/tools/build-legal.py --publish`. Scrive le pagine senza note interne in `sito-web/publish-preview/` e l'elenco dei punti aperti (chi decide) in `publish-preview/OPEN-POINTS.md`, con i passi per portarle in `dist`. Finché esce con un errore **non si pubblicano**.
- Il testo dipende anche dalla risposta A/B sul montaggio automatico in `app/DA-DECIDERE.md`.
- Se non lo fai: pubblichi bozze con i segni in vista.

## 6. Dopo la pubblicazione (chi: Tommaso o dev; cambia `tuodominio.com`)
- [ ] Le 8 pagine rispondono 200 (le tre home e Support, Privacy, Terms, Delete my data, Credits):
  ```
  for p in "" it/ es/ support.html privacy.html terms.html delete-data.html licenses.html; do curl -sL -o /dev/null -w "$p %{http_code}\n" https://tuodominio.com/$p; done
  ```
- [ ] 3 lingue: apri `/`, `/it/`, `/es/` e usa il selettore EN IT ES; poi da iPhone con "Riduci movimento" attivo.
- [ ] 404: `curl -s -o /dev/null -w '%{http_code}\n' https://tuodominio.com/non-esiste/prova` deve dare `404`, e la pagina deve dire "This cut didn’t make it."
- [ ] Blocco per Google tolto: `curl -sI https://tuodominio.com/ | grep -i x-robots-tag` non deve stampare nulla; `curl -s https://tuodominio.com/robots.txt` deve avere `Allow: /`. L'indirizzo di prova invece deve restare chiuso: `curl -sI https://vaultrek-site.pages.dev/ | grep -i x-robots-tag` stampa `noindex`.
- [ ] Link legali: dal piè di pagina si aprono Privacy, Terms, Support, Delete my data e Credits.
- [ ] Facoltativo, punteggi del sito vero: `python3 -I sito-web/tools/lighthouse.py online https://tuodominio.com/`.
