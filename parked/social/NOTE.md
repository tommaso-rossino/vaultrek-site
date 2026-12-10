# Sezione "Post it. Plan it. See how it did" messa da parte (T1729, 09/12/2026)

La 1.0 non pubblica sui social, quindi la sezione `#social` della home è stata tolta nelle 3 lingue. Niente è online.

## Frasi tolte

- Tutta la sezione: "Publish", "Post it. Plan it. See how it did.", "Connect your accounts", "Plan the week" (Post now / schedule), "See how it did", "Publishing is included in your plan", le 4 schermate, "Our pick / Best time", "No made-up numbers", "Example account" (18 chiavi `s.*`, in `texts.json` qui accanto, EN/IT/ES).
- Sezione "A day of editing" (`day.s3` e `day.skip`), perché dicevano che pubblica l'app:
  - EN "then post from the app." -> "then post."
  - IT "poi pubblica dall'app." -> "poi pubblica."
  - ES "y publica desde la app." -> "y publica."
  - Testi di prima in `day-texts-before.json`. Restano i titoli "POST." e "Posted": è il creator che pubblica (il video si condivide con qualsiasi app).
- Pricing, FAQ, nav e meta: non c'era niente da togliere.

## Non toccato, da decidere

- `delete-data.html` ha la sezione 2 "Your social accounts" ("Disconnect the account in the app").
- `privacy.html` e `terms.html` parlano di pubblicazione e programmazione. Sono bozze legali generate da `legale/`.

## Cosa è conservato

- `section.html` (il blocco HTML com'era, con il commento) e `texts.json`, in questa cartella.
- `css/social.css`, `js/social.js`, `img/social/`, `tools/proof-social.py`: restano al loro posto, la pagina non li carica e `dist/` non li contiene.

## Per rimetterla quando la pubblicazione torna

1. `index.html`: `section.html` fra `#cine` e `#pricing`; `<link rel="stylesheet" href="css/social.css">` dopo `cine.css`; `<script data-chunk="far" data-src="js/social.js"></script>` dopo `cine.js`.
2. `lang/texts.json`: rimettere le chiavi di `texts.json` dentro `texts` (e, se serve, i testi di `day-texts-before.json`).
3. `tools/pack.py`: `social.css` in fondo a `CSS_ORDER`, `SCRIPTS = 14`, togliere il filtro di `img/social`.
4. `'social'` fra `cine` e `pricing` in `tools/check-links.cjs` (`SECTIONS`) e `tools/proof-ibrido.py` (`ORDER`).
5. `tools/peso.py`: rimettere le misure e il tetto di 150 KB di `#social` (versione precedente nel git di `sito-web/`).
6. `python3 -I tools/build-lang.py && bash tools/premerge.sh && python3 -I tools/proof-social.py`.

`park.py` e `unwire.py` sono gli script usati una volta sola per la rimozione.

## delete-data.html (T1777, 09/12/2026)

Sezione "Your social accounts" e le frasi sugli account collegati tolte da `sito-web/delete-data.html` e da `marketing/site/delete-data.html`. Il blocco è in `delete-data-removed.html`, qui accanto. Il punto "Non toccato" su `delete-data.html` è chiuso.
