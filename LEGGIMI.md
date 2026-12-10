# Sito Vaultrek "F Lama"

Il sito vero, costruito a pezzi a partire dal prototipo `design/sito-animato/f-lama/`.
Scheletro (T1445): testata, sezioni nell'ordine finale, footer, pagine legali, font e foto pronti.
Chiusura (T1451): peso, Lighthouse, tastiera, anteprima sempre accesa, pacchetto per Cloudflare.
Hero animato (T1447), `story` e `ULTRA` (T1448), "The AI proposes" (T1449), prezzi, FAQ, banner DOWNLOAD e barra di avanzamento (T1450).

Lingue (T1455): la home è in inglese (`/`), italiano (`/it/`) e spagnolo (`/es/`). Tutto spiegato in `LINGUE.md`.

**Link dello store:** si mette in un punto solo, `js/config.js` (`DOWNLOAD_URL`). Vuoto = i pulsanti dicono "Coming soon"; con il link `https://` diventano "Download Vaultrek" e lo aprono.

## Come si guarda

```
bash sito-web/serve.sh
```

Apre il sito sulla porta 8800 e stampa l'indirizzo da aprire anche dal telefono (stessa rete Wi-Fi).

## Cartelle

| Cartella | Cosa c'è |
|---|---|
| `index.html` | la home in inglese: sezioni `hero`, `story`, `ultra`, `ai`, `pricing`, `faq`, `download` |
| `lang/texts.json` | tutti i testi della home nelle tre lingue (unico file) |
| `it/index.html` `es/index.html` | la home in italiano e spagnolo: le scrive `tools/build-lang.py`, non si toccano a mano |
| `privacy.html` `terms.html` `support.html` `delete-data.html` | pagine legali: testo di `marketing/site/`, con testata, footer e stile della home (T1462) |
| `licenses.html` | "Credits & licenses" (T1574): librerie, font e foto con autore e licenza, solo in inglese. Il blocco fra `licenses:start` e `licenses:end` lo scrive `tools/make-licenses.mjs`: non si tocca a mano |
| `DA-CONTROLLARE.md` | scritto da `make-licenses.mjs`: le licenze da far guardare a un avvocato (oggi 1, GSAP) |
| `css/legal.css` | unico foglio di stile delle 5 pagine legali (stessi font, colori, testata e footer della home; non caricano `js/`) |
| `css/site.css` | stile della home: colori chiaro/scuro, testata, pulsanti, footer, mobile |
| `css/hero.css` | stile dell'hero: è già lo stato finale, così senza JavaScript o con movimento ridotto la pagina è completa |
| `js/site.js` | comportamento della home, senza librerie |
| `js/hero.js` | animazioni dell'hero: entrata, sezione ferma mentre si scorre, telefono, cursore |
| `css/story.css` | stile di `story` (3 passi) e `ultra` (parola tagliata): di base è la pagina ferma, la classe `sa` messa da `story.js` accende la versione bloccata |
| `js/story.js` | animazioni di `story` e `ultra`: sezione ferma mentre si scorre, telefono che cambia schermata, lama che taglia la parola |
| `img/ultra/` | la foto larga (h05, crinali, senza volti) che riempie le lettere di ULTRA |
| `css/ai.css` `js/ai.js` | sezione "The AI proposes" (T1449): il css è lo stato finale, il js costruisce muro e fila e li anima con lo scroll |
| `js/config.js` | l'unica impostazione del sito: `DOWNLOAD_URL`, il link dell'App Store |
| `css/giorno.css` `js/giorno.js` | sezione "Un giorno di montaggio" (`#day`, T1537-T1539) fra `#ai` e i prezzi: il css è lo stato finale (5 blocchi fermi), il js blocca la scena e la fa avanzare con lo scroll (100 posizioni); un paragrafo `.skip` la racconta a VoiceOver |
| `css/end.css` `js/end.js` | prezzi (3 righe con numeri che contano), FAQ, banner DOWNLOAD inclinato, barra rossa di avanzamento, telefono dell'hero che segue il mouse (T1450): il css è lo stato finale, il js aggiunge il movimento |
| `js/scroll-sequence.js` | lettore di fotogrammi guidato dallo scroll (T1493): NON ancora caricato dalla home, aspetta il mockup approvato di T1491. Prova: `python3 -I sito-web/tools/proof-sequence.py` (pagina `prove/7-sequence/demo.html`); elenco dei fotogrammi con i byte: `tools/make-sequence-manifest.py`.<br>Caricamento (T1500): il preloader aspetta solo il gruppo 1 (i primi 12 fotogrammi + uno ogni 8 + l'ultimo); il manifest ne dichiara il peso (`firstBytes`) e lo script si ferma se supera 1,5 MB.<br>La percentuale è byte ricevuti / byte dichiarati dal manifest (non fotogrammi contati) e non scende mai; a 100 la pagina si apre.<br>Il resto arriva dopo, a gruppi da 16, prima i fotogrammi vicini a dove si è nello scroll; un fotogramma che manca è sostituito dal più vicino già scaricato. La prova con la rete finta lenta (porta 8818) è dentro `proof-sequence.py`.<br>Prova memoria su iPhone (T1524): `prove/7-sequence/demo-96.html` con 96 fotogrammi finti 720x1280 (`frames-720/`, `manifest-96.json`) o 72 da 540x960 (`#manifest=manifest-72.json`); li rifà `python3 -I sito-web/tools/make-test-frames.py [larghezza altezza numero]`; controllo in rete locale: `python3 -I sito-web/prove/T1524/check-lan.py [porta] [manifest]` |
| `js/vendor/` | GSAP, ScrollTrigger e Lenis serviti da noi, con `LICENSE-*.txt` e `VERSIONS.json` |
| `fonts/` | Archivo Black, Inter, JetBrains Mono (woff2) con la loro licenza `OFL-*.txt` |
| `img/clip/` | le foto senza volti in webp; `PESO.md` dice quanto pesano |
| `og/` | `og-home.png`, 1200x630: la foto dell'hero vero per le anteprime dei link (la rifà `tools/make-og.py`) |
| `favicon.svg` `favicon-48.png` `apple-touch-icon.png` | le icone del sito |
| `robots.txt` `sitemap.xml` `_headers` `_redirects` | file per Google e per Cloudflare Pages (cache, sicurezza, indirizzi brevi) |
| `dist/` | il pacchetto da pubblicare, creato da `tools/pack.py`: non si modifica a mano |
| `prove/` | le foto di controllo, una cartella per passo |
| `tools/` | gli strumenti qui sotto |

## Strumenti

| Comando | A cosa serve |
|---|---|
| `python3 -I sito-web/tools/fetch-fonts.py` | scarica di nuovo font e licenze |
| `python3 -I sito-web/tools/make-webp.py` | rifà i webp dalle foto del prototipo, poi lancia `peso.py` |
| `bash sito-web/tools/peso.sh` | pesa la pagina (foto, JS, CSS, font, prima schermata; normale, gzip, brotli) e scrive `PESO.md` |
| `bash sito-web/tools/premerge.sh` | prima di un merge: rifà `dist/` e controlla i pesi (JS iniziale < 40 KB gzip, totale < 70 KB gzip); finisce con `PREMERGE OK` o `PREMERGE FAIL` |
| `python3 -I sito-web/tools/copy-legal.py` | ricopia le pagine legali da `marketing/site/` e riscrive il loro `<head>`. ATTENZIONE: rimette l'aspetto vecchio, quindi si ferma se manca `--overwrite-redesign` (T1462) |
| `python3 -I sito-web/tools/build-lang.py` | riscrive `it/index.html` e `es/index.html` da `index.html` e `lang/texts.json`, e la riga "solo in inglese" delle pagine legali; da lanciare dopo ogni modifica ai testi |
| `python3 -I sito-web/tools/check-lang.py [files\|live\|photos]` | controlla le tre lingue (nessuna chiave visibile, niente inglese rimasto, stessi file, nessun reindirizzamento, titolo entro 3 righe) e fa le foto dell'hero in `prove/lingue/` (porta 8809); deve finire con `all good` |
| `node sito-web/tools/make-licenses.mjs [--check]` | riscrive `licenses.html` e `DA-CONTROLLARE.md` da `js/vendor/` (intestazioni, `VERSIONS.json`, `LICENSE-*.txt`), `fonts/OFL-*.txt` e le liste foto di `design/sito-animato/clip/`; da lanciare dopo ogni libreria, font o foto nuova. Con `--check` non scrive e fallisce se la pagina non è aggiornata; esce con 1 se trova una fonte che non conosce |
| `bash sito-web/tools/check-links.sh` | controlla tutti i link delle 24 pagine (home in 3 lingue + 5 legali + `404.html` + 15 della lista d'attesa), `lang`, `canonical`, `hreflang` e selettore; per la 404 anche `noindex`, niente sitemap, link solo da `/`, nessuna chiave di traduzione visibile; deve finire con `0 broken` |
| `python3 -I sito-web/tools/build-waitlist.py` | scrive le 15 pagine della lista d'attesa (T1479): `confirmed`, `already-confirmed`, `link-expired`, `unsubscribed`, `unsubscribe-failed` in `/`, `/it/`, `/es/`, dai testi di `lang/waitlist.json`. Non si toccano a mano. Ci si arriva solo dai link delle mail: il server (`SITE_URL`, vedi `backend/WAITLIST.md`) risponde al link con un rinvio a queste pagine. Sono `noindex`, fuori da `sitemap.xml`, senza script e senza token nell'indirizzo |
| `python3 -I sito-web/tools/proof-waitlist.py <cartella backend/dev-server>` | prova le pagine della lista d'attesa: accende il sito (8813) e il server vero (8814) con un database usa e getta, si iscrive nelle 3 lingue, apre i link veri delle mail, controlla che finiscano sulla pagina giusta, fa le foto in `prove/waitlist-conferma/` e controlla movimento ridotto, `noindex` e sitemap; deve finire con `all good` |
| `python3 -I sito-web/tools/add-waitlist-privacy.py` | aggiunge a `privacy.html` la sezione 21 sulla lista d'attesa, parola per parola da `legale/waitlist.md` 7.1 (bozza per l'avvocato, con i suoi segni). Da rilanciare dopo ogni `copy-legal.py`, che riscrive la pagina senza la sezione |
| `python3 -I sito-web/tools/proof-404.py` | prova la pagina 404 (T1472): accende `serve.sh` sulla porta 8812, chiede un indirizzo che non esiste, fa le 4 foto in `prove/404/` e controlla che con movimento ridotto sia ferma; deve finire con `all good` |
| `python3 -I sito-web/tools/proof.py [nome]` | fa le foto 1440 e 390, chiaro e scuro, in `prove/<nome>/` (con nome `legal` fotografa le pagine legali, inizio e footer; con `licenses` la pagina crediti); fallisce se c'è un errore, una richiesta a un altro sito o un font mancante |
| `python3 -I sito-web/tools/fetch-vendor.py` | riscarica GSAP, ScrollTrigger e Lenis con npm in `js/vendor/` (mai ScrollSmoother) |
| `python3 -I sito-web/tools/proof-hero.py [photos\|checks]` | foto dell'hero in `prove/2-hero/` e controlli: errori, richieste esterne, cosa anima GSAP, movimento ridotto fermo; deve finire con `all good` |
| `python3 -I sito-web/tools/proof-ai.py [photos\|checks]` | foto e controlli di "The AI proposes" in `prove/4-ai/` (porta 8801); deve finire con `all good` |
| `python3 -I sito-web/tools/proof-giorno.py [photos\|checks]` | "Un giorno di montaggio": ogni scena per posizione, il ritorno indietro, la versione calma, in `prove/8-giorno/` (porta 8819); `all good` |
| `python3 -I sito-web/tools/proof-day.py [photos\|checks]` | chiusura di "Un giorno di montaggio" (T1539): foto a 0/25/50/75/100 % chiaro e scuro + calma (`prove/8-giorno/day-*.png`), h2, testo per VoiceOver e contrasti del rosso in 3 lingue (porta 8820); confronto col prototipo in `prove/8-giorno/confronto.md`; `all good` |
| `python3 -I sito-web/tools/proof-story.py [photos\|checks]` | foto di `story` e `ultra` in `prove/3-story-ultra/` (8 punti dello scorrimento, 1440 e 390, chiaro e scuro, più movimento ridotto) e gli stessi controlli dell'hero; deve finire con `all good` |
| `python3 -I sito-web/tools/proof-end.py [photos\|checks\|all]` | foto e controlli di prezzi, FAQ, banner e footer in `prove/5-fondo/` (porta 8805): testi, link dello store, ancore, movimento ridotto fermo; deve finire con `all good` |
| `swift sito-web/tools/eval-url.swift url larghezza altezza [--pre js] espr1 [espr2 ...]` | apre la pagina fuori schermo e stampa il valore delle espressioni JS; usato da `proof-end.py` |
| `python3 -I sito-web/tools/make-ultra.py` | rifà `img/ultra/h05-wide.webp` dalla foto del prototipo |
| `swift sito-web/tools/check-js.swift url larghezza altezza` | il controllo senza foto usato da `proof-hero.py` e `proof-story.py` |
| `bash sito-web/tools/install-preview.sh [remove]` | accende (o toglie) l'anteprima che resta attiva sulla porta 8800: vedi `ANTEPRIMA.md` |
| `python3 -I sito-web/tools/pack.py [--domain dominio] [--clean-urls]` | crea `dist/`, il pacchetto per Cloudflare Pages: un css, due js rimpiccioliti, file sotto `/v/<codice>/`; deve finire con `links: 0 broken`. Non pubblica niente |
| `bash sito-web/scripts/preview-tunnel.sh [start\|stop\|status] [--ttl secondi] [--skip-build]` | anteprima con link temporaneo `https://…trycloudflare.com` (T1576): build, `dist/` su porta 4173 con `noindex`, tunnel cloudflared senza account, chiusura da sola dopo 6 ore; link in `prove/preview/URL.txt`, istruzioni in `prove/preview/COME-SI-USA.md`. `python3 -I sito-web/scripts/check-preview.py` controlla tutte le pagine dal link pubblico. Non pubblica sul dominio vero |
| `python3 -I sito-web/tools/serve-dist.py [porta]` | serve `dist/` solo su questo Mac, compresso e con la cache come Cloudflare (porta 8807) |
| `python3 -I sito-web/tools/lighthouse.py [nome] [indirizzo]` | Lighthouse mobile, risultati in `prove/6-lighthouse/`; `lighthouse-details.py nome controllo...` mostra i dettagli; `--desktop` per il computer, `--out=prove/<cartella>` per salvare altrove |
| `python3 -I sito-web/tools/lighthouse-ibrido.py before\|after\|compare` | Lighthouse prima/dopo della home ibrida (mediana di 3 giri, telefono e computer), risultati e verdetto in `prove/9-lighthouse-ibrido/lighthouse.summary.json` |
| `python3 -I sito-web/tools/proof-final.py [indirizzo]` | controlli di tastiera e movimento ridotto, 1440 e 390; deve finire con `all good` |
| `python3 -I sito-web/tools/make-og.py` | rifà le tre immagini `og/og-home*.png` (una per lingua) dall'hero vero (serve l'anteprima accesa) |

Per pubblicare: `DEPLOY-CLOUDFLARE.md`. Per guardarlo dal telefono: `ANTEPRIMA.md`.

Indirizzi utili per le prove: `#reduced` mostra la pagina come con "riduci movimento"; `#snap,t=4.2` ferma l'hero a entrata finita con il filmato a 4,2 s.

## Regole

- Si animano solo `transform` e `opacity`. Unica eccezione: le linee rosse che si disegnano (`stroke-dashoffset`).
- Niente ScrollSmoother. GSAP + ScrollTrigger e Lenis sono in `js/vendor/`, serviti dal nostro sito.
- Con "riduci movimento" niente animazioni, niente sezione ferma, niente Lenis, niente cursore.
- Mai `vector-effect:non-scaling-stroke` sulle linee (si rompe in Safari).
- Niente CDN: font, librerie e foto stanno tutti in questa cartella.
- Solo le foto senza volti già in `img/clip/`. Mai prendere da `_grezze/` o da `_vecchi-con-volti/`.
- Il rosso `#cf2a24` va solo su segni e fondi (lama, pulsante, fascia): mai su testo piccolo.
- Sui testi vince T1421. Finché l'app non è sullo store il pulsante dice "Coming soon".
- `[DOMAIN]` è un segnaposto: `pack.py` lo sostituisce con `SITE_URL` (un solo punto: `seo.config.json`, oggi `https://example.invalid`). `sitemap.xml` e `robots.txt` li scrive `pack.py`, non si toccano a mano. Finché `SITE_INDEXABLE` è `false` il pacchetto è fuori da Google (`SEO.md`, T1626).
- Codice, commenti e script in inglese.
- Un testo si cambia in `index.html` e in `lang/texts.json`, poi `build-lang.py`: mai dentro `it/` o `es/`.

## Licenze

Tutto è elencato per il pubblico in `licenses.html` ("Credits & licenses", T1574), scritta da `tools/make-licenses.mjs`.
Lenis è MIT (`js/vendor/LICENSE-lenis.txt`). GSAP ha la sua licenza standard gratuita: `js/vendor/LICENSE-gsap.txt` raccoglie le dichiarazioni del pacchetto, `js/vendor/LICENSE-gsap-standard.txt` è il testo intero (versione del 30/04/2025, salvata il 19/11/2026). Il parere interno (`legale/gsap-licenza.md`) NON va sulla pagina: i suoi punti aperti sono in `DA-CONTROLLARE.md`.
I tre font sono OFL 1.1: il testo è in `fonts/OFL-*.txt`. Le foto vengono da Unsplash: autori in `design/sito-animato/clip/LICENZE.md`, prove in `clip/licenze-pdf/INDICE.md`. Una foto nuova entra nella pagina solo se è in tutti e due.
