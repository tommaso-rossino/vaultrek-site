# Pubblicare il sito su Cloudflare Pages

> **Domanda per Tommaso: pubblico il sito su un indirizzo online?**
> Servono due cose che fai tu: **il dominio** (lo scegli e lo compri tu) e **un account Cloudflare** (lo crei tu, piano Free).
> Finché non rispondi non si pubblica niente: oggi il sito si vede solo in casa (`ANTEPRIMA.md`). Nessun account è stato creato.

Stato al 18/11/2026: il pacchetto è pronto e provato sul Mac, **niente è online**.

## Cosa è già pronto

| Cosa | Dove | A cosa serve |
|---|---|---|
| Pacchetto da caricare | `sito-web/dist/` (lo crea `tools/pack.py`) | solo i file del sito: niente strumenti, prove o note |
| Regole di cache e sicurezza | `_headers` | css, js, font e foto stanno in `/v/<codice>/` e restano in memoria un anno; a ogni modifica il codice cambia da solo. Le pagine no: si aggiornano subito |
| Indirizzi brevi | `_redirects` | `/help`, `/privacy-policy`, `/delete` ecc. portano alla pagina giusta |
| Per Google | `robots.txt`, `sitemap.xml` | elenco delle 5 pagine |
| Pagina 404 | `404.html` (T1472) | Cloudflare Pages la serve da solo, con stato 404, per ogni indirizzo che non esiste: non serve nessuna regola in `_redirects`. Ha `noindex` e non sta in `sitemap.xml`; i suoi link partono tutti da `/` |
| Anteprima dei link | `og/og-home.png` (1200x630, 102 KB) | la foto che esce quando si incolla il link in chat o sui social |

Misure del pacchetto (`PESO.md` e `prove/6-lighthouse/`): Lighthouse mobile **98 prestazioni, 100 accessibilità, 100 buone pratiche, 100 SEO** servito compresso come farà Cloudflare; prima schermata 221 KB.

## Prima di pubblicare (4 cose da sistemare, non tecniche)

1. **Privacy e Terms: manca la revisione dell'avvocato.** Dal 19/11 (T1486) `privacy.html` e `terms.html` hanno il testo delle bozze aggiornate in `legale/` (`privacy-policy.md`, `terms-of-use.md`), con la lista d'attesa: privacy sezione 21 "Waitlist" e sezione 9 corretta (teniamo l'email della lista d'attesa), terms sezione 10. Sono ancora bozze con le note `[TO BE CONFIRMED]`: l'avvocato le deve rivedere prima di andare online. Quando cambia il testo in `legale/` si rifanno con `python3 -I sito-web/tools/build-legal.py` (aggiorna anche `marketing/site/`, tiene testata e footer nuovi), poi `build-lang.py`, `check-links.sh` e `proof.py legal`. Non usare `copy-legal.py`: rimette l'aspetto vecchio.
2. **Licenza GSAP — fatto (19/11, T1490).** Testo intero in `js/vendor/LICENSE-gsap-standard.txt` (con URL e data di lettura) e parere breve in `legale/gsap-licenza.md` (bozza per l'avvocato; resta una domanda sulla riga "utenti non pagano" del riassunto GSAP).
3. **Statistiche.** Il sito non ne ha: nessun cookie, nessun banner. Se le vuoi è una decisione a parte (`PUBBLICAZIONE-SITO.md`, sezione 5).
4. **Pulsante.** Dice "Coming soon" finché `js/config.js` non ha il link dell'App Store. Quando lo metti, rifai anche la foto di anteprima: `python3 -I sito-web/tools/make-og.py`.

## Passi (circa 30 minuti, più l'attesa del dominio)

1. **Tommaso:** compra il dominio da un registrar a tua scelta, intestato a te o all'azienda, con verifica in due passaggi.
2. **Tommaso:** crea l'account Cloudflare (gratis) con verifica in due passaggi. "Add a domain", piano **Free**, poi dal registrar metti i due nameserver che Cloudflare ti mostra. Può volerci qualche ora. Se il dominio ha già dei record (per esempio la posta di Resend), copiali prima.
3. **Dev:** prepara il pacchetto con il dominio vero:
   ```
   SITE_URL=https://tuodominio.com SITE_INDEXABLE=true python3 -I sito-web/tools/pack.py
   SITE_URL=https://tuodominio.com SITE_INDEXABLE=true node sito-web/scripts/check-seo.mjs
   ```
   Deve finire con `links: 0 broken`. Il controllo deve dire `check-seo OK`. Senza le due variabili il pacchetto è quello di anteprima (indirizzo finto `https://example.invalid`, `noindex` su ogni pagina, `robots.txt` chiuso) e non va caricato sul dominio vero. I due valori di partenza stanno in un solo file, `seo.config.json` (T1626, vedi `SEO.md`).
4. **Tommaso o dev, dal sito Cloudflare:** "Workers & Pages" > "Create" > "Pages" > "Upload assets" (caricamento diretto). Nome del progetto: `vaultrek-site`. Trascina la cartella `dist/` e premi "Deploy". Nessun comando di build, nessun repository.
5. Cloudflare dà un indirizzo di prova `vaultrek-site.pages.dev`: aprilo da iPhone e controlla la lista qui sotto. Questo indirizzo resta fuori da Google (regola in `_headers`).
6. "Custom domains": aggiungi `tuodominio.com` e `www.tuodominio.com`. Poi una regola di reindirizzamento da `www` al dominio senza `www` (Rules > Redirect Rules), così esiste un solo indirizzo.
7. Per aggiornare il sito dopo: rifai il passo 3 e carica di nuovo `dist/` nello stesso progetto ("Create deployment").

## Da controllare al primo caricamento (in locale non si può)

- **Indirizzi senza `.html`.** Cloudflare Pages di solito porta `/privacy.html` a `/privacy`. Se succede, rifai il pacchetto con `--clean-urls` (scrive gli indirizzi senza `.html` in canonical e sitemap) e metti gli stessi indirizzi su App Store Connect.
- **Pagina 404.** Un indirizzo inventato (per esempio `/non-esiste/prova`) deve mostrare la pagina "This cut didn’t make it." con stato 404, non la pagina grigia di Cloudflare.
- **Cache.** Un file sotto `/v/` deve rispondere `cache-control: public, max-age=31536000, immutable`; `index.html` no.
- **Indirizzo di prova fuori da Google.** `https://vaultrek-site.pages.dev/` deve rispondere `x-robots-tag: noindex`; il dominio vero no.
- **Anteprima del link.** Incolla il link in iMessage e in un controllo di anteprime (per esempio opengraph.xyz): deve uscire la foto con il titolo.
- **iPhone vero.** Scorri tutta la pagina in Safari: sezioni ferme, telefono, parola tagliata, FAQ; poi con "Riduci movimento" attivo.
- **Lighthouse sul dominio vero:** `python3 -I sito-web/tools/lighthouse.py online https://tuodominio.com/`.

## Limiti e costi

Piano Free di Pages: 0 $ per un sito statico. Limiti letti in `ricerca/studio-web/hosting.md`: 20.000 file e 25 MiB per file (il pacchetto ha 83 file, circa 1,3 MB), 500 build al mese (il caricamento diretto non ne usa). Due punti lì segnati come **non verificati**: banda "illimitata" non scritta nelle pagine lette, e uso commerciale del piano Free non letto nei Termini. Costo del dominio non verificato.

Fonti: `ricerca/studio-web/hosting.md` (T1271), `marketing/site/PUBBLICAZIONE-SITO.md` (T1426).
