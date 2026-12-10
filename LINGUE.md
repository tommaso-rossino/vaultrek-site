# Lingue del sito: EN, IT, ES (T1455)

La home esiste in tre lingue: `/` (inglese), `/it/` (italiano), `/es/` (spagnolo).
Le pagine sono le stesse, con le stesse animazioni: cambiano solo i testi.

## Come funziona

- **Un solo file con i testi:** `lang/texts.json`. Ogni voce ha le tre versioni (`en`, `it`, `es`).
- **`index.html` è la pagina inglese, scritta a mano.** Ogni testo che cambia con la lingua ha `data-i18n="chiave"`.
- **`python3 -I sito-web/tools/build-lang.py`** scrive `it/index.html` e `es/index.html` partendo da `index.html`.
  Va rilanciato dopo ogni modifica a `index.html` o a `lang/texts.json`. Le due pagine generate non si toccano a mano.
- **Nessun JS e nessun CSS copiato:** le tre pagine caricano gli stessi file. I pochi testi scritti dagli script
  (fumetti dell'hero, righe di "The AI proposes", pulsante "Download Vaultrek") stanno in un blocco dati dentro la pagina.
- Se l'inglese di `index.html` e quello di `lang/texts.json` non coincidono, lo script si ferma e dice quale voce:
  così non si può cambiare l'inglese dimenticando le traduzioni.

## Per cambiare un testo

1. Cambia l'inglese in `index.html` **e** la voce in `lang/texts.json` (tutte e tre le lingue).
2. `python3 -I sito-web/tools/build-lang.py`
3. `python3 -I sito-web/tools/check-lang.py` (deve finire con `all good`) e `bash sito-web/tools/check-links.sh` (`0 broken`).

## Selettore, indirizzi, memoria

- Selettore `EN IT ES` nella testata e nel footer. La lingua attuale è in grassetto con il segno rosso e non è un link.
- `<html lang>`, `canonical`, `og:url`, `og:locale`, titolo e descrizione sono per lingua; ogni pagina ha i link `hreflang`
  (en, it, es, x-default = inglese). `sitemap.xml` ha anche `/it/` e `/es/`.
- La lingua dell'ultima home aperta viene salvata nel browser (`localStorage`, voce `vaultrek-lang`).
  **Non c'è nessun reindirizzamento automatico:** chi apre `/` resta su `/` anche se aveva scelto l'italiano.
- La memoria serve solo alle pagine in inglese (sotto).

## Pagine solo in inglese

`privacy.html`, `terms.html`, `support.html`, `delete-data.html` restano in inglese (sono testi legali: una traduzione va
approvata a parte). Chi ha scelto italiano o spagnolo vede in cima una riga nella sua lingua:

- IT: «Questa pagina è disponibile solo in inglese. Torna al sito in italiano»
- ES: «Esta página solo está disponible en inglés. Volver al sitio en español»

Il link "Home" di quelle pagine porta alla home della lingua scelta. Le righe le scrive `build-lang.py`;
`copy-legal.py` lo richiama da solo quando ricopia le pagine da `marketing/site/`.

## Prezzi

Uguali all'inglese: nessuna cifra, nessuna valuta, nessun nome di piano. Gli stessi numeri provvisori (7 giorni, 4 video, 30%).

## Da dove vengono i testi

L'inglese vero è quello di `index.html` (T1421, `marketing/sito-lama-testi.md`).
Le traduzioni di T1268 (`marketing/studio-web/testi/it.md`, `es.md`) sono **più vecchie**: sono scritte per una struttura
a 10 pagine che non esiste più, e l'inglese di T1446 (`marketing/sito-web/testi-pagine.md`) è diverso da quello della pagina.
Quindi: **la fonte è l'inglese della pagina**; da T1268 ho tenuto il glossario e le frasi che c'erano ancora.

Glossario di T1268, rispettato:

| Inglese | Italiano | Spagnolo |
|---|---|---|
| first cut | primo montaggio | primer corte |
| AI | AI | IA |
| video | video | video (senza accento) |
| you | tu | tú |
| clips | le clip (invariato) | los clips |
| timeline | timeline | línea de tiempo |

| Parte della pagina | Italiano e spagnolo |
|---|---|
| Menu, pulsanti, "In arrivo" / "Próximamente" | termini di T1268 |
| Sottotitolo dell'hero, 3 passi, "L'AI propone. Decidi tu." | T1268 adattato all'inglese nuovo |
| **Titolo dell'hero** | **nuovo** (vedi sotto) |
| Testi di `story`, `ULTRA`, righe di "The AI proposes" | nuovi, tradotti dall'inglese della pagina |
| Prezzi e crediti, 4 domande | nuovi, tradotti dall'inglese della pagina (in T1268 i prezzi erano diversi) |
| Titolo, descrizione, og | nuovi, tradotti dall'inglese della pagina |
| Riga delle pagine in inglese | nuova |

## Da far rileggere a un madrelingua prima del lancio

1. **Titolo.** Inglese: "Cut straight to the good part."
   - IT: «Vai dritto al **meglio**.» La versione letterale «Vai dritto alla parte migliore.» è troppo larga a 1440 px:
     il punto andava a capo da solo e la scritta sopra finiva sulla linea rossa. `check-lang.py` ora blocca i titoli oltre 3 righe.
   - ES: «Ve directo a la **mejor parte**.» (non «a lo mejor», che in spagnolo vuol dire "forse").
   - In inglese "cut" è anche il taglio del montaggio: il gioco di parole in italiano e spagnolo si perde.
2. **Tutti i testi nuovi** della tabella sopra, soprattutto prezzi e domande (parole come "si riportano" / "se acumulan" per i video non usati).
3. **Spagnolo:** è uno spagnolo neutro (`es`, `og:locale` `es_ES`). Se il mercato è l'America Latina: "video" va già bene, da rivedere "teléfono" e il tono.
4. **«Un giorno di montaggio»** (T1537, chiavi `day.*`): l'inglese è quello del prototipo e lo rilegge il marketing in T1536; italiano e spagnolo sono una prima stesura.
   Da guardare: «Butta dentro tutta la giornata.», «Tiene le 4 migliori.», «Suelta el día entero.», «Se queda con los 4 mejores.». Gli orari sono a 24 ore (19:42) in italiano e spagnolo.

## Lasciato in inglese apposta

- **Lo schermo del telefono di «Un giorno di montaggio»** (Today, clips, IMG_4127, REEL, "golden hour, no filter", l'ora 7:42): stessa regola, l'app è in inglese.
- **Lo schermo del telefono** (Export, Safe zones, Edit, Text, Audio, Look, "Tap a clip to edit it", "SUMMER 2026"): l'app oggi è in inglese, il sito la mostra com'è.
- **Le richieste scritte all'AI:** “Make a 15 s summer reel” e `make it 30 seconds, fast cuts`. L'app capisce "30 seconds" e "fast" in inglese: una frase tradotta mostrerebbe una cosa che l'app non fa.
- **Nomi di funzioni e pulsanti dell'app** (regola di T1268): Auto edit, Describe your video, Settings, Manage account, Delete account, Buy a pack. Nella domanda sui crediti la prima volta c'è la spiegazione tra parentesi.
- **ULTRA** e **VAULTREK** (parole grafiche), **FAQ** (etichetta sopra le domande), **Privacy** e **Terms** nel footer (regola di T1268).
- Il nome della pagina **Delete my data** dentro l'ultima risposta, con «(in inglese)» / «(en inglés)» accanto.
- I numeri animati `15.0 s` e i tempi `0:30`, `0:58`: li scrivono gli script, uguali in tutte le lingue. I numeri nei testi invece seguono la lingua (2,148 / 2.148 / 2148).

## Immagine di anteprima dei link

`python3 -I sito-web/tools/make-og.py` fa tre immagini: `og/og-home.png`, `og-home-it.png`, `og-home-es.png`.
Se quella di una lingua manca, la pagina usa quella inglese.
