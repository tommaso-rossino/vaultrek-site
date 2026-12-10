# Decisione sul sito: si tiene quello di oggi (23/11/2026, T1821)

**Decisione di Tommaso, 23/11/2026:** "il sito mi piace com'è ora". Il sito da tenere è quello che c'è adesso in
`sito-web/`: home ibrida (hero "Cut straight to the good part", scena A "Dal girato al primo taglio", "Un giorno di
montaggio", sezione social, prezzi, FAQ), in 3 lingue (EN / IT / ES), chiaro e scuro, versione calma per "Riduci
movimento". Da qui in poi non si cerca più una direzione nuova: si prepara solo la pubblicazione.

## A cosa si riferisce (la versione approvata)

- **Scheda di riferimento:** `design/sito-vero-anteprima/SCHEDA.md` (T1565, aggiornata il 20/11/2026): anteprima in casa
  su porta 8800, Lighthouse IN BUDGET (telefono 86, computer 97, prima schermata 239,6 KB), pacchetto `sito-web/dist/`
  non pubblicato.
- **Commit:** repository `sito-web/` (separato da `app/`), ramo `feature/T1585-sito`, ultimo commit
  **`aca028c`** "T1585: split JS, lazy scenes" (parte da `a6576d4` "Base: sito-web before T1585"). Il pacchetto
  `dist/` è stato rifatto il 21/11 (cartella asset `/v/dcd1981e6b/` nella scheda T1565).
- **Limite onesto:** ho letto il commit dai file di `.git` (git è negato ai team), non ho confrontato la cartella di lavoro
  con il commit. Se `sito-web/` ha file modificati dopo `aca028c`, il QA via link (T1577) guarda comunque la cartella
  di oggi: è quella che Tommaso ha visto.
- Nessuna pubblicazione fatta, nessun account Cloudflare toccato, nessun dominio comprato.

## Direzioni NON da realizzare (chiuse)

| Direzione | Dove sta | Stato |
|---|---|---|
| Scroll a scene fisse, "cinema" (T1717, pagina T1718, prova iPhone T1719, ritocchi T1729/T1752/T1753) | `design/sito-cinema/` | **Sospeso e chiuso**: resta solo come archivio |
| Direzione 4 (un telefono che racconta in 7 scene) | `design/sito-direzione-4/` | **Non si fa** |
| Direzione 5 ("Monta tu", la pagina che il visitatore monta) | `design/sito-direzione-5/` | **Non si fa** |
| Scene fisse con rampa buio/luce (T1803/T1804) e la proposta finale "La pagina che fa giorno" (T1828) | `design/sito-scene/`, `design/sito-finale/` | **Non si fa**: la bozza di ticket dev in `design/sito-finale/SCHEDA.md` **non va registrata** |
| Concetti E (Pellicola) e F (Lama) come direzioni a sé; A/B/C/D dei "tre concetti" | `design/sito-animato/`, `design/sito-nuovo/` | **Non si fa**: la lama dell'hero e la scena A sono già dentro il sito di oggi, il resto è scartato |
| Altri mockup di sito (v2, confronto, ibrido come gara) | `design/sito-v2/`, `design/sito-confronto/`, `design/sito-ibrido/` | Archivio, nessun lavoro |

Le cartelle `design/sito-*` restano come archivio: non si cancellano, non si riprendono.

## Cosa chiedo al PM

- **Non aprire altri ticket di nuove direzioni del sito** (scroll a scene, cinema, telefono unico, "Monta tu", nuove
  home). Se Tommaso vuole un ritocco al sito di oggi, è un ticket piccolo su `sito-web/`, non una gara.
- Non registrare la bozza ticket di `design/sito-finale/SCHEDA.md`.
- Chiudere come "non più necessari" i ticket della tabella sotto.

## Ticket già scritti

**Restano utili (si tengono):**

| Ticket | Perché |
|---|---|
| **T1577** QA del sito via link | Serve per provare il sito di oggi da iPhone con il link temporaneo (T1576, `sito-web/tools/preview-tunnel.sh`) |
| **T1585** budget del peso | Fatto: JS in 3 pezzi (core/near/far) con limiti 40/70 KB; `tools/premerge.sh` lo controlla a ogni cambio |
| **T1478** modulo lista d'attesa | **Resta sospeso**: serve prima la scelta di Tommaso su server pubblico o modulo spento (vedi `DA-DECIDERE.md`, T1627). Server (T1469) e pagine di conferma (T1479) sono pronti |
| **T1545** testi "Un giorno di montaggio" in 3 lingue | Già sostituito da **T1550** (fatto 20/11, testi approvati en/it/es): non serve altro lavoro, resta come storico |

**Diventano inutili (da chiudere):**

| Ticket | Perché |
|---|---|
| **T1718** pagina `sito-web/cinema` | La direzione cinema è chiusa |
| **T1719** prova iPhone vero della scena 2 del cinema | Lo stesso: non c'è più la pagina da provare |
| T1717, T1729, T1752, T1753 (cinema: prototipo e difetti) | Stessa direzione chiusa |
| T1803/T1804 (scene) e T1828 (bozza "pagina che fa giorno") | Direzione scartata, il ticket dev di T1828 non va aperto |
| Qualunque ticket su direzione 4 e 5 ("Monta tu") | Scartate |

Non ho trovato nel registro un T1577 scritto: l'ho tenuto come me lo ha descritto il PM (QA via link).

## Cosa resta da fare per pubblicare (solo Tommaso)

Vedi `DA-DECIDERE.md`, voce "Pubblicare il sito" (T1627) e `sito-web/PUBBLICAZIONE.md`: dominio, account Cloudflare Pages,
lista d'attesa (server o modulo spento), mail (Resend), revisione legale di Privacy e Terms.
