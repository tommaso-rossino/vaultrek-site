# Statistiche delle visite (Cloudflare Web Analytics) — oggi SPENTE
1. Il sito conta le visite solo se, quando si crea il pacchetto, c'è la variabile `SITE_ANALYTICS_TOKEN`. Senza, nelle pagine non c'è niente.
2. **Prima di accenderle** leggi `legale/sito-statistiche.md` (T1629): serve l'ok dell'avvocato e la frase nuova nella Privacy, in EN/IT/ES, pubblicata insieme.
3. L'account Cloudflare lo crea Tommaso. Il token si prende nel pannello: Analytics & Logs > Web Analytics > Add a site > "Manual setup"; è il codice dopo `"token":` nello script mostrato. Non usare l'attivazione automatica.
4. Per accendere: `SITE_ANALYTICS_TOKEN=<token> SITE_URL=https://tuodominio.com SITE_INDEXABLE=true python3 -I sito-web/tools/pack.py`, poi si carica `dist/`. Per spegnere: rifai il pacchetto senza la variabile e caricalo di nuovo.
5. Lo script va solo nelle pagine pubbliche (home EN/IT/ES con prezzi e FAQ, Support, Privacy, Terms, Delete my data, Credits). Mai nella pagina 404, nelle pagine della lista d'attesa, nell'anteprima (`SITE_INDEXABLE=false`, tunnel) e in sviluppo.
6. Nessun cookie e nessuna memoria nel browser. Parte dopo il caricamento della pagina e non parte se il browser manda "Global Privacy Control" o "Do Not Track".
7. Controllo: `bash sito-web/tools/premerge.sh` (passo `analytics`) deve finire con `PREMERGE OK`.
