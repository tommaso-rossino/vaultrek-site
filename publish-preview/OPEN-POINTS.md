# Open points before publishing Privacy and Terms

Written by `tools/build-legal.py --publish`: do not edit by hand. **315 open points.** Do not publish.

## Which folder goes online

`sito-web/dist/`, built by `sito-web/tools/pack.py` from the pages in `sito-web/` (`PUBBLICAZIONE.md`, step 2;
`DEPLOY-CLOUDFLARE.md`). `app/dist-sito/` is not in the publishing guide: do not upload it.
`pack.py` does not read `publish-preview/`: until step 4, `dist/` holds the draft pages with their notes.

## Steps

1. Close the points below in `legale/privacy-policy.md` and `legale/terms-of-use.md`.
2. `python3 -I sito-web/tools/build-legal.py --publish` until it ends with exit code 0.
3. `python3 -I sito-web/tools/build-legal.py` (draft pages and `marketing/site/`), then `build-lang.py`.
4. Copy `publish-preview/privacy.html` and `terms.html` over `sito-web/privacy.html` and `terms.html`
   (running step 3 again puts the notes back).
5. `bash sito-web/tools/check-links.sh`, then `pack.py` as in `PUBBLICAZIONE.md` and upload `sito-web/dist/`.

"Who decides" is guessed from the words of each point: check it.

## privacy.html (182)

| # | Section | Where | Who decides | Text |
|---|---|---|---|---|
| 1 | Vaultrek — Privacy Policy | left in the text | Tommaso | [TO BE CONFIRMED] |
| 2 | 1. Who we are | left in the text | Tommaso | [TO BE CONFIRMED — legal entity name] |
| 3 | 1. Who we are | left in the text | Tommaso | [TO BE CONFIRMED] |
| 4 | 1. Who we are | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address] |
| 5 | 2. Information we collect | removed note | dev | [TO BE CONFIRMED — with dev: whether the library is switched on at launch, and what stays of a design after the account is deleted.] |
| 6 | 2. Information we collect | removed note | Tommaso | [TO BE CONFIRMED — the full-screen "Update Vaultrek" notice has no "Continue offline" button, only the softer notice has one: check the sentence about editing on the phone.] |
| 7 | 2. Information we collect | removed note | Tommaso, attorney, dev | [T1499 — DRAFT; files and lines in "Sources in the code". Plan names, numbers of videos and prices are still provisional in the code, so none is written here. TO BE CONFIRMED: a link to pay on our website is in the code but switched off (Tommaso decides after the lawyer's opinion); if it is switched on, this paragraph, section 6 and the App Store privacy label must be updated.] |
| 8 | 2. Information we collect | left in the text | Tommaso | [TO BE CONFIRMED — period] |
| 9 | 2. Information we collect | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address] |
| 10 | 4. AI processing | removed note | Tommaso, dev | [Checked on 10/12/2026: the project goes up whole (src/ai/montage-engine.ts:742-746), so the plan also carries each clip's original file name (src/timeline/types.ts:72), where the file sits on the phone (src/timeline/types.ts:25-40) and its speech text (src/timeline/types.ts:70). [TO BE CONFIRMED with Tommaso/Dev: remove these fields from what we send, or list them here; until then, do not publish a sentence that says file names are never sent.]] |
| 11 | 4. AI processing | removed note | Tommaso, dev | [~/.local/share/video-tools/regia.py:571-589,1039-1085 (the chain is Gemini first, then Claude, then DeepSeek). [TO BE CONFIRMED with Tommaso: the list of providers allowed at launch, the plan or contract with each one, whether they keep the data or train on it, and where they process it.]] |
| 12 | 4. AI processing | removed note | Tommaso | [TO BE CONFIRMED: write "we do not allow our providers to train on your content" only after the contract or plan with each provider says so; see data-inventory 2.2 and 2.4. If a provider cannot guarantee it, remove it from the list or reverse this sentence.] |
| 13 | 4. AI processing | removed note | attorney | [T995 — DRAFT for the attorney.] |
| 14 | 4. AI processing | removed note | attorney, dev | [backend/dev-server/src/montage-retention.mjs; [Question for the attorney: do the nightly copies of our database (the newest 14 are kept) count as holding project data? See "Questions for the attorney", T995 questions B1-B2.]] |
| 15 | 4. AI processing | removed note | Tommaso, attorney | [Attorney to confirm that these companies are "service providers" under CCPA/CPRA; this depends on their contracts.] |
| 16 | 4. AI processing | removed note | attorney | [Attorney: notice for footage of children who are not users, COPPA question 12 in section 20.] |
| 17 | 4. AI processing | removed note | attorney, dev | [Attorney: legal basis, opt-out for EU/UK and de-identification wording, legale/motore-impara.md section 5, questions 1-5. Chat path checked in code (only a defect tag is counted, the text is dropped). Separate point, not changed by this ticket: a chat request with no objective defect can still become a personal style note of your brand (T911), so "we do not use your text" must stay limited to the counter: question 4.] |
| 18 | 4. AI processing | removed note | Tommaso, attorney | [Attorney: this covers the saved record only. The sentence you type in the chat first passes through the AI model that answers you (see "Chat with the assistant" above and the open question on the AI provider training and retention terms).] |
| 19 | 4. AI processing | left in the text | Tommaso | [TO BE CONFIRMED: Anthropic's retention period and training terms for API customers] |
| 20 | 4. AI processing | left in the text | Tommaso | [TO BE CONFIRMED — period] |
| 21 | 4. AI processing | left in the text | Tommaso | [TO BE CONFIRMED — section on who at Vaultrek can see your data] |
| 22 | 4. AI processing | left in the text | Tommaso | [Y days — TO BE CONFIRMED] |
| 23 | 4. AI processing | left in the text | Tommaso | [privacy email — TO BE CONFIRMED] |
| 24 | AI partners | removed note | attorney, dev | [T1656 — DRAFT for lawyer review. Checked again on 10/12/2026 against the engine that runs in production (~/.local/share/video-tools/regia.py:571-589: the chain is Gemini first, then Claude, then DeepSeek; Grok and Twelve Labs only when switched on) and against the account server that answers the chat (app/backend/dev-server/src/montage/agent.mjs:18-19: Claude). The public policies were opened on 9/12/2026. This is the list the consent sheet "Send clips to our server?" no longer shows: since T1654 the sheet names no company and points here.] |
| 25 | AI partners | removed note | Tommaso, attorney | [TO BE CONFIRMED — attorney: whether each company is a "service provider" under CCPA/CPRA, which depends on the contract we sign with it; no data processing agreement with the four has been read yet.] |
| 26 | AI partners | removed note | Tommaso | [TO BE CONFIRMED: that our account is under those terms.] |
| 27 | AI partners | removed note | Tommaso | [TO BE CONFIRMED with Tommaso: whether our key is on a paid project. Until then we do not write that Google does not train on your content.] |
| 28 | AI partners | removed note | attorney | [TO BE CONFIRMED — attorney.] |
| 29 | AI partners | removed note | attorney | [TO BE CONFIRMED — attorney: the sentence to publish, and whether a company that cannot guarantee it must be removed from the list before launch.] |
| 30 | AI partners | removed note | attorney | [TO BE CONFIRMED — attorney: whether we must ask the partners to delete on request.] |
| 31 | AI partners | left in the text | Tommaso | [TO BE CONFIRMED — its own privacy policy, not read yet] |
| 32 | AI partners | left in the text | Tommaso | [the DeepInfra data-privacy page.] |
| 33 | AI partners | left in the text | Tommaso | [its data-privacy page; Google keeps the prompts and responses of the paid service for a limited period to detect violations of its policy; xAI not read.] |
| 34 | AI partners | left in the text | Tommaso | DeepInfra: its privacy policy says it will not "store, sell, or train using this data unless we have your explicit consent". TO BE CONFIRMED: the same for the plan we use, |
| 35 | AI partners | left in the text | Tommaso | How long they keep it. TO BE CONFIRMED for each of the four: the retention of API content under the plan we use. Anthropic points to its data processing agreement; DeepInfra to  On our side the copies are kept as section 4 says. |
| 36 | 6. Sharing | removed note | attorney | [Attorney: confirm this stays true for the AI companies in the next bullet, which depends on their contracts.] |
| 37 | 6. Sharing | removed note | Tommaso, dev | [TO BE CONFIRMED — which providers, their plan or contract, region, retention and training terms; the list is read from the engine in "AI partners" above (~/.local/share/video-tools/regia.py:571-589). Sign-in and hosting providers: Part B, section 17.] |
| 38 | 6. Sharing | removed note | attorney | [Drafting note: the attorney may want standard wording on legal requests, business transfers and protecting rights. Section 9 covers privacy rights requests.] |
| 39 | 7. Retention and deletion | removed note | attorney, dev | [T995 — DRAFT; attorney to review, including whether database backups hold project data (T995 question B1). TO BE CONFIRMED — data-inventory open point #14: the uninstall behavior.] |
| 40 | 7. Retention and deletion | removed note | attorney, dev | [T1153 — replaces the old sentence that said the engine copies were not erased; the server queues the folders for removal when a project, brand or account row goes (backend/dev-server/src/server.mjs, trigger on montage_projects; montage-retention.mjs). Give a time only if the attorney requires one.] |
| 41 | 7. Retention and deletion | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address] |
| 42 | 8. Children | removed note | dev | [TO BE CONFIRMED — data-inventory open point #7: confirm the minimum age (13+ or higher, for example 17+ if the App Store age rating requires it) and that no content is child-directed. The App Store age-rating answers must match this section.] |
| 43 | 8. Children | removed note | Tommaso | [TO BE CONFIRMED: if accounts ship, add an age check at sign-up, for example a neutral date-of-birth screen.] |
| 44 | 8. Children | removed note | attorney | [Attorney: whether COPPA or a state law applies to footage of children uploaded by a parent, and what notice or consent we need from the creator (question 12, section 20).] |
| 45 | 8. Children | removed note | attorney | [Attorney to confirm the COPPA wording and whether a "mixed audience" analysis is needed.] |
| 46 | 8. Children | removed note | attorney | [Attorney to review state teen-privacy laws.] |
| 47 | 8. Children | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address] |
| 48 | 9. California and US state privacy rights | removed note | attorney | [Attorney to confirm which state laws apply and whether any threshold for the company is met.] |
| 49 | 9. California and US state privacy rights | removed note | Tommaso, attorney | [TO BE CONFIRMED with the attorney — this holds only if each provider's contract forbids using the data for its own purposes, training and resale (data-inventory section 2.4, question 4 in section 20). T829: if a provider is used on a personal subscription with other terms, this sentence cannot be published.] |
| 50 | 9. California and US state privacy rights | removed note | attorney | [Attorney: whether footage of faces and voices is "sensitive personal information" or biometric data under any state law.] |
| 51 | 9. California and US state privacy rights | removed note | attorney | [T1485 — draft: this corrects the old site sentence saying we hold no data on our servers, which would be false the day the waitlist form goes live. Attorney to confirm.] |
| 52 | 9. California and US state privacy rights | removed note | attorney | [TO BE CONFIRMED: add a web form or a toll-free number only if the attorney says the law requires it for this business.] |
| 53 | 9. California and US state privacy rights | removed note | attorney | [TO BE CONFIRMED — confirm with the attorney.] |
| 54 | 9. California and US state privacy rights | removed note | Tommaso | [TO BE CONFIRMED: appeal process for Colorado, Connecticut, Virginia and similar states] |
| 55 | 9. California and US state privacy rights | removed note | attorney, dev | [TO BE CONFIRMED: attorney to decide if a "Shine the Light" statement (California Civil Code §1798.83) is needed.] |
| 56 | 9. California and US state privacy rights | removed note | Tommaso | [TO BE CONFIRMED if a website is added.] |
| 57 | 9. California and US state privacy rights | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address; until a separate address exists, the support address shown in Settings → Support] |
| 58 | 10. Security | removed note | dev | [TO BE CONFIRMED — encryption in transit on the production server (the dev server is on a local network), who can read the engine folder, and access controls.] |
| 59 | 10. Security | removed note | Tommaso, dev | [B296b — facts: src/auth/http-provider.ts, src/auth/apple-provider.ts. TO BE CONFIRMED — security review of keeping the tokens in a file instead of the Keychain. B314: Delete account also removes the separate Apple file (src/auth/local-provider.ts, auth/apple-profiles.json; test in src/projects/archive-chat.test.ts).] |
| 60 | 10. Security | removed note | attorney | [TO BE CONFIRMED with the attorney.] |
| 61 | 11. Changes to this policy | removed note | Tommaso | [TO BE CONFIRMED: how we notify — in-app message, email to the address of your account — and a notice period.] |
| 62 | 12. Contact | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address] |
| 63 | 12. Contact | left in the text | Tommaso | [TO BE CONFIRMED — legal entity name and address] |
| 64 | 12. Contact | left in the text | Tommaso | [TO BE CONFIRMED — only if required, see section 9] |
| 65 | 12. Contact | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address] |
| 66 | 13. Your Vaultrek account on our servers | removed note | Tommaso | [TO BE CONFIRMED — hashing method, or managed sign-in service [PROVIDER — auth]] |
| 67 | 13. Your Vaultrek account on our servers | removed note | Tommaso | [TO BE CONFIRMED: and [PROVIDER — purchase service] if used] |
| 68 | 13. Your Vaultrek account on our servers | removed note | attorney | [attorney] |
| 69 | 13. Your Vaultrek account on our servers | removed note | attorney | [proposed wording — draft for the attorney] |
| 70 | 13. Your Vaultrek account on our servers | removed note | Tommaso, dev | [TO BE CONFIRMED with Tommaso/Dev: remove them, or list them here] |
| 71 | 13. Your Vaultrek account on our servers | left in the text | Tommaso | [X days] |
| 72 | 13. Your Vaultrek account on our servers | left in the text | Tommaso | [Y days] |
| 73 | 14. Signing in with Apple (and Face ID) | removed note | attorney, dev | [T1637 — DRAFT, draft for lawyer review; texts and questions in legale/apple-faceid-privacy.md, facts in legale/data-inventory.md section 2octies. In the code, on in release builds (src/auth/sso-config.ts: only a development build can hide it; scripts/build-archive.sh sets EXPO_PUBLIC_SSO_APPLE=1; B311, checked on 2026-12-08). Google and Facebook sign-in do not exist today: if added, this section must be extended and Sign in with Apple kept (App Store rule 4.8).] |
| 74 | 14. Signing in with Apple (and Face ID) | removed note | attorney, dev | [B311 — revocation is in the code: backend/dev-server/src/auth.mjs (deleteAccount revokes the stored Apple token before deleting the account; a failure is logged and the deletion goes on), backend/dev-server/src/apple-revoke.mjs; it works only when the server has Apple's key (APPLE_SIGNIN_* settings), see section 6. Attorney question 2 in apple-faceid-privacy.md.] |
| 75 | 15. Sync between your devices | removed note | Tommaso | [TO BE CONFIRMED with product] |
| 76 | 16. AI analysis on our servers | removed note | Tommaso, attorney | [State the providers' own retention, if any: to be decided with Tommaso and the attorney.] |
| 77 | 16. AI analysis on our servers | left in the text | Tommaso | [PROVIDER — AI: currently Google Gemini, then Anthropic Claude, then DeepInfra/DeepSeek; xAI Grok and Twelve Labs only when switched on — TO BE CONFIRMED] |
| 78 | 17. Service providers and sub-processors | removed questions | attorney | A. How long does Resend keep the content of each individual email (not found in its DPA or public pages)? What may we say in this policy, and can the retention be shortened in the Resend dashboard? |
| 79 | 17. Service providers and sub-processors | removed questions | attorney | B. Is accepting Resend's standard DPA (<https://resend.com/legal/dpa>) enough (SCCs, DPF, CCPA/CPRA "service provider" terms: use only for the service, no sale, no sharing), and who accepts it for the company? |
| 80 | 17. Service providers and sub-processors | removed question for the attorney | attorney | Open question for the attorney: use of Cloudflare's Free plan for a commercial website (its Self-Serve Agreement has no general ban on commercial use but bars collecting credit-card information on Free sites, which we do not do — [TO VERIFY]). |
| 81 | 17. Service providers and sub-processors | removed planning note | Tommaso | (SPEC plans Google Gemini) |
| 82 | 17. Service providers and sub-processors | removed note | attorney | [attorney: confirm whether a named list and change notice are required] |
| 83 | 17. Service providers and sub-processors | removed note | attorney | [T305 — from the T140 draft, section (d); TO BE REVIEWED BY AN ATTORNEY. T1656: the list that prevails is the table in "AI partners" above (four companies, what each one receives, for which function, its own policy, and what its public terms say about training and retention). The bullets below are the older draft of the same list and are kept only for the attorney's review; they differ from the table in one point: Anthropic also receives frames of the clips when our engine falls back to it.] |
| 84 | 17. Service providers and sub-processors | removed note | Tommaso | [TO BE CONFIRMED: contract, plan and training terms.] |
| 85 | 17. Service providers and sub-processors | removed note | Tommaso | [TO BE CONFIRMED: plan and terms.] |
| 86 | 17. Service providers and sub-processors | removed note | Tommaso | [TO BE CONFIRMED with Tommaso: whether they are allowed at launch.] |
| 87 | 17. Service providers and sub-processors | removed note | Tommaso | [TO BE CONFIRMED: where it runs at launch.] |
| 88 | 17. Service providers and sub-processors | removed note | attorney | [Draft for attorney — not legal advice; see open questions A and B below. T1485: before, this paragraph said "system emails only"; the waitlist is a new use of Resend, and whether the launch notice counts as "marketing" is question 4 in legale/waitlist.md section 9.] |
| 89 | 17. Service providers and sub-processors | removed note | Tommaso, attorney | [TO BE CONFIRMED: marketing emails ("tips") have their own provider decision — see legale/consenso-mail.md; attorney: is the waitlist launch notice "marketing"?] |
| 90 | 17. Service providers and sub-processors | removed note | Tommaso, attorney | [Attorney: the free Resend plan sends at most 100 emails a day, so for a large launch email the company may move to a paid plan — a business decision, not a legal point; see ricerca/sito-hosting-e-notify-me.md section 1.] |
| 91 | 17. Service providers and sub-processors | removed note | attorney | [T25 — DRAFT, attorney to review; source: ricerca/sito-hosting-e-notify-me.md sections 3, 4 and 8] |
| 92 | 17. Service providers and sub-processors | removed note | attorney | [attorney: standard wording] |
| 93 | 17. Service providers and sub-processors | removed note | Tommaso, attorney | [TO BE CONFIRMED after providers are chosen — see attorney questions on transfers] |
| 94 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER — hosting] |
| 95 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER region] |
| 96 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER — database/storage] |
| 97 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER region] |
| 98 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER — auth] |
| 99 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER — AI] |
| 100 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER region] |
| 101 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER — purchase service, e.g. RevenueCat] |
| 102 | 17. Service providers and sub-processors | left in the text | Tommaso | [OPTION — if chosen: Cloudflare Workers and the D1 database, jurisdiction "US", chosen when the database is created] |
| 103 | 17. Service providers and sub-processors | left in the text | Tommaso | [if the option is chosen: the waitlist data of section 21 — email address, consent record, language, page of origin, status] |
| 104 | 17. Service providers and sub-processors | left in the text | Tommaso | [D1: United States] |
| 105 | 17. Service providers and sub-processors | left in the text | Tommaso | [TO VERIFY — not found] |
| 106 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER — logging] |
| 107 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER region] |
| 108 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER — backups] |
| 109 | 17. Service providers and sub-processors | left in the text | Tommaso | [PROVIDER region] |
| 110 | 17. Service providers and sub-processors | left in the text | Tommaso | [OPTION, only if Tommaso chooses it: the waitlist program runs on Cloudflare Workers and the list is kept in a Cloudflare D1 database, jurisdiction "US" (the location is chosen only when the database is created).] |
| 111 | 17. Service providers and sub-processors | left in the text | Tommaso | [TO VERIFY] |
| 112 | 18. How long we keep data, and backups | removed note | Tommaso, attorney | [All periods are placeholders for the attorney and Tommaso.] |
| 113 | 18. How long we keep data, and backups | removed note | attorney | [attorney] |
| 114 | 18. How long we keep data, and backups | removed note | attorney | [attorney] |
| 115 | 18. How long we keep data, and backups | removed note | attorney | [attorney] |
| 116 | 18. How long we keep data, and backups | removed note | attorney | [attorney] |
| 117 | 18. How long we keep data, and backups | removed note | attorney | [T995: the database is copied every night and the newest 14 copies are kept; the video files are not in it — question for the attorney B1] |
| 118 | 18. How long we keep data, and backups | left in the text | Tommaso | [X days] |
| 119 | 18. How long we keep data, and backups | left in the text | Tommaso | [Y days — TO BE CONFIRMED] |
| 120 | 18. How long we keep data, and backups | left in the text | Tommaso | [X days] |
| 121 | 18. How long we keep data, and backups | left in the text | Tommaso | [Y days] |
| 122 | 18. How long we keep data, and backups | left in the text | Tommaso | [Y days] |
| 123 | 18. How long we keep data, and backups | left in the text | Tommaso | [Y days] |
| 124 | 18. How long we keep data, and backups | left in the text | Tommaso | [Z years] |
| 125 | 18. How long we keep data, and backups | left in the text | Tommaso | [N days] |
| 126 | 18. How long we keep data, and backups | left in the text | Tommaso | [Y days] |
| 127 | 18. How long we keep data, and backups | left in the text | attorney | [period: attorney] |
| 128 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | removed note | attorney | [T995 — no exact time promised; [X days] only if the attorney requires one] |
| 129 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | removed note | attorney | [attorney] |
| 130 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | removed note | attorney | [T1153 — contents in legale/richieste-dati.md section 1.5; TO BE CONFIRMED with the attorney] |
| 131 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | removed note | Tommaso | [TO BE CONFIRMED] |
| 132 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | removed note | attorney | [attorney: confirm times and appeals] |
| 133 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [Y days] |
| 134 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [Z years] |
| 135 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [privacy email address — until a separate one exists, the support address] |
| 136 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [10 business days] |
| 137 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [45 days] |
| 138 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [45 days] |
| 139 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [13+ — TO BE CONFIRMED] |
| 140 | 19. Deleting your account, and your access and deletion rights (CCPA/CPRA and other US state laws) | left in the text | Tommaso | [privacy email address] |
| 141 | 20. Questions for the attorney (Part B) | removed section | attorney | Data transfer |
| 142 | 20. Questions for the attorney (Part B) | removed section | attorney | 1. Where will servers and the AI provider process data ([PROVIDER] regions)? Do we need US-only processing, and what must we disclose if data goes abroad? |
| 143 | 20. Questions for the attorney (Part B) | removed section | attorney | 2. If EU/UK users can download the app, which transfer mechanism applies (SCCs, Data Privacy Framework) or do we block those countries at launch? |
| 144 | 20. Questions for the attorney (Part B) | removed section | attorney | 3. Which sub-processors must be named in the policy, which DPAs do we need, and must we notify users of changes to the list? |
| 145 | 20. Questions for the attorney (Part B) | removed section | attorney | 4. Is sending a proxy video or frames to an AI provider a disclosure to a "service provider/contractor" (not a "sale" or "sharing") under CCPA/CPRA, and which contract terms are required (no training, no resale, deletion)? |
| 146 | 20. Questions for the attorney (Part B) | removed section | attorney | 5. Can we promise "deleted right after analysis" and "not used for training" given the provider's own retention and abuse-monitoring rules? |
| 147 | 20. Questions for the attorney (Part B) | removed section | attorney | 6. Are the retention periods [N days], [Y days], [Z years] acceptable, and may deleted data stay in backups until they roll off? |
| 148 | 20. Questions for the attorney (Part B) | removed section | attorney | [T995 B1 — backups] The nightly copies of our database (newest 14 kept, about 14 days) hold account data and the montage project rows (ids, dates, the last montage plan with titles, texts and subtitles), but not the video files. Do they count as "project data", and may a deleted project or account remain in a copy until it rotates out? Does the policy have to say so? (If the machine running the engine is backed up some other way, to confirm with Tommaso, does the same question apply to the video files?) |
| 149 | 20. Questions for the attorney (Part B) | removed section | attorney | [T995 B2 — wording] Is "promptly" enough for deleting the montage files (project deleted, 14 days from the upload, account deleted), given that the phone may be offline and the server retries? May we say that the montage plan stays with the project until the user deletes it? |
| 150 | 20. Questions for the attorney (Part B) | removed section | attorney | 7. Are our deadlines for access and deletion requests compatible with CCPA/CPRA and other state laws, and what is the appeal process? |
| 151 | 20. Questions for the attorney (Part B) | removed section | attorney | 8. Which breach-notification laws apply to the data we will hold, and what must the policy say? |
| 152 | 20. Questions for the attorney (Part B) | removed section | attorney | 9. Is the Sign in with Apple token revocation at deletion mandatory, and is our wording about Apple, Google and Facebook sign-in enough? |
| 153 | 20. Questions for the attorney (Part B) | removed section | attorney | Email provider (Resend) — open (T969), same as A and B in section 17: (A) how long does Resend keep the content of each individual email? Not found. (B) Is accepting Resend's DPA (SCCs, DPF, CCPA/CPRA service-provider terms) enough, and who accepts it? |
| 154 | 20. Questions for the attorney (Part B) | removed section | attorney | Minors (COPPA) |
| 155 | 20. Questions for the attorney (Part B) | removed section | attorney | 10. Is Vaultrek "directed to children" or "mixed audience", given that creators may film children? |
| 156 | 20. Questions for the attorney (Part B) | removed section | attorney | 11. What minimum age should we set (13+, 16+, 17+), and what age screen is needed at sign-up? What do we do with an account that says it is under 13? |
| 157 | 20. Questions for the attorney (Part B) | removed section | attorney | 12. Videos may show children who are not our users (the creator's children) and reach an AI provider. Does COPPA or a state law apply to this footage, and what notice or consent do we need from the creator? |
| 158 | 20. Questions for the attorney (Part B) | removed section | attorney | 13. Do state teen-privacy and age-appropriate-design laws apply to ages 13–17, and is "no sale or sharing" enough? |
| 159 | 20. Questions for the attorney (Part B) | removed section | attorney | 14. Must the App Store age rating, the Privacy Nutrition Label (email, ids, purchases, linked to you) and this policy match, and who signs them off? |
| 160 | 20. Questions for the attorney (Part B) | removed section | attorney | 15. Is verifiable parental consent needed anywhere if the service stays 13+ and under-13 accounts are deleted on discovery? |
| 161 | 21. Waitlist (website "Get early access" list) | removed note | attorney | [T1485 — DRAFT for the attorney; text from legale/waitlist.md section 7.1, same numbers] |
| 162 | 21. Waitlist (website "Get early access" list) | removed note | Tommaso, attorney | [Optional, only if the attorney agrees: a hash of your IP address and browser, to prevent abuse and to show that the confirmation was made.] |
| 163 | 21. Waitlist (website "Get early access" list) | removed note | Tommaso, attorney | [Attorney: whether GDPR/UK GDPR applies; optional EU/UK paragraph in legale/waitlist.md section 7.1.] |
| 164 | 21. Waitlist (website "Get early access" list) | removed note | Tommaso | [TO VERIFY: how long Cloudflare keeps the counters.] |
| 165 | 21. Waitlist (website "Get early access" list) | removed note | attorney | [TO BE CONFIRMED with the attorney — same open point as in section 9] |
| 166 | 21. Waitlist (website "Get early access" list) | removed note | attorney | [proposal: our own target, shorter than the 45 days in section 9; attorney to confirm] |
| 167 | 21. Waitlist (website "Get early access" list) | removed note | attorney | [Attorney: is the hash enough, how long do we keep it — question 6 in legale/waitlist.md section 9 — and the period goes here.] |
| 168 | 21. Waitlist (website "Get early access" list) | removed note | Tommaso | [TO BE CONFIRMED — legal name and address] |
| 169 | 21. Waitlist (website "Get early access" list) | removed note | attorney | [Attorney: questions 1-16 of legale/waitlist.md section 9 apply to this section; the section goes live together with the form, never after it.] |
| 170 | 21. Waitlist (website "Get early access" list) | left in the text | Tommaso | [OPTION — if chosen: and keeps the list in a database in the United States (Cloudflare D1)] |
| 171 | 21. Waitlist (website "Get early access" list) | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address] |
| 172 | 22. Face ID and the Keychain token | removed note | attorney, dev | [T1637 — DRAFT, draft for lawyer review. Checked on 2026-12-09: the switch is in Settings › Account (src/screens/settings.tsx), and the Keychain code and the "Welcome back" screen are in the app (src/auth/biometric-vault.ts, src/screens/welcome-back.tsx).] |
| 173 | 22. Face ID and the Keychain token | removed note | attorney, dev | [Keychain items can stay on a device after the app is deleted: dev/attorney to confirm what we say (question 5 in apple-faceid-privacy.md).] |
| 174 | 23. Push notifications | removed note | attorney, dev | [T1696 — DRAFT for lawyer review; facts and code lines in legale/data-inventory.md section 2nonies; App Privacy answer in legale/push-appprivacy.md. In the server code (T1661-T1663); the app part (T1664) was still in the ticket folder when this was written: re-check before publishing.] |
| 175 | 23. Push notifications | removed note | attorney | [attorney] |
| 176 | 23. Push notifications | removed note | attorney | [attorney: wording] |
| 177 | 23. Push notifications | left in the text | Tommaso | [Y days] |
| 178 | 24. Social accounts and publishing (removed from the app) | removed note | attorney, dev | [T1706 — DRAFT for lawyer review. The app no longer has "Scan my brand", the results screen or the link to social accounts (T1679, T1680, T1681); the server code is still there: backend/dev-server/src/server.mjs, src/brand-scan.mjs, src/social/.] |
| 179 | 24. Social accounts and publishing (removed from the app) | removed note | attorney, dev | [TO BE CONFIRMED with dev: whether data from builds that had these features is deleted or kept, and for how long; attorney: the wording.] |
| 180 | Open points before publication | removed section | Tommaso, dev | Part B (sections 13–20, server backend) describes the live server: accounts, sign-in, DELETE /v1/me, push tokens, montage service, sync and brands are in backend/dev-server/src/server.mjs [B313]. Items still marked as planned inside it (for example the montage rating, T975) and the placeholders for providers and time periods must be re-verified row by row against the real backend before publication. |
| 181 | Open points before publication | removed section | Tommaso, attorney | All items marked [TO BE CONFIRMED] above. Main ones: legal entity, address and privacy email (sections 1, 12); minimum age and age rating (8); accounts in the first release (2, 7); AI provider, retention and training terms (4); the web payment link (2); the direct hand-over to Instagram Stories (6); how policy changes are notified (11); response times and appeal process (9); Photos permission wording and the unused camera permission (2); exports left outside the project folder (7). The attorney should also confirm that "Data Not Collected" is the right App Store label on the final build. |
| 182 | Numbering | left in the text | Tommaso, attorney | Section 20 was for the attorney and is gone: renumber the next sections in the draft, or accept the gap. |

## terms.html (133)

| # | Section | Where | Who decides | Text |
|---|---|---|---|---|
| 1 | Vaultrek — Terms of Use | left in the text | Tommaso | [TO BE CONFIRMED] |
| 2 | Vaultrek — Terms of Use | left in the text | Tommaso | [TO BE CONFIRMED — legal entity name, postal address, contact email] |
| 3 | 1. Acceptance and eligibility | removed note | dev | [TO BE CONFIRMED — the minimum age (13+ or higher, e.g. 17+ if the App Store age rating requires it) must match the privacy policy and the App Store age-rating answers; privacy-policy open point #7.] |
| 4 | 1. Acceptance and eligibility | removed note | attorney | [TO BE CONFIRMED — whether parental consent is required for all minors or only below a given age, and how it is shown or collected (if at all). Attorney to confirm the wording, including contract-capacity rules for minors in the states where the App is offered.] |
| 5 | 1. Acceptance and eligibility | removed note | attorney | [Attorney to confirm whether Apple's standard EULA applies, or a custom EULA is needed, and the Apple third-party-beneficiary wording is in section 10.] |
| 6 | 2. Your account | removed note | Tommaso, attorney, dev | [B296b — DRAFT for attorney review. Accounts are held on our server (src/auth/http-provider.ts); the app offers email and password, and Sign in with Apple, which is on in release builds (src/auth/sso-config.ts). Google and Facebook sign-in are off.] |
| 7 | 2. Your account | removed note | attorney | [T1637 — DRAFT, draft for lawyer review.] |
| 8 | 2. Your account | removed note | Tommaso | [TO BE CONFIRMED — procedure and notice; see section 12 on termination.] |
| 9 | 2. Your account | left in the text | Tommaso | [TO BE CONFIRMED — contact email] |
| 10 | 3. License to use Vaultrek | removed note | attorney | [Attorney to confirm the Apple usage-rules reference.] |
| 11 | 3. License to use Vaultrek | removed note | Tommaso | [TO BE CONFIRMED — see section 6] |
| 12 | 3. License to use Vaultrek | removed note | attorney | [Attorney to confirm the open-source notice. The App includes third-party open-source libraries under their own licenses; their notices are listed in section 10 and on the "Licenses" screen of the App. The team's license review of libraries and music is a separate document.] |
| 13 | 4. Your content | removed note | attorney | [T995 — DRAFT: attorney to review.] |
| 14 | 4. Your content | removed note | attorney, dev | [T829 — facts verified in src/ai/consent.ts, src/ai/motoreRun.ts, src/ai/motore.ts; attorney to review.] |
| 15 | 4. Your content | removed note | Tommaso | [TO BE CONFIRMED — "we do not use it to train AI models" is about us; whether our AI providers train on it depends on their contracts and plans, which are not confirmed (Privacy Policy, section 4). Do not publish a promise about the providers until Tommaso confirms. In the draft, the license is also needed for the montage service, because that is where Your Content is copied.] |
| 16 | 4A. Voiceover (recording your voice) | removed note | attorney | [T182 — DRAFT for attorney review. Facts: legale/musica-voce.md sections 3–5 and the microphone text in app.json ("Vaultrek uses the microphone only when you record a voiceover."). The Privacy Policy side is ticket T140, not touched here.] |
| 17 | 4A. Voiceover (recording your voice) | removed note | attorney | [Attorney: all-party-consent states and the role of the App as a tool; legale/musica-voce.md question 8.] |
| 18 | 4A. Voiceover (recording your voice) | removed note | Tommaso | [TO BE CONFIRMED — wording and age; see section 1.] |
| 19 | 4B. Music from your Files | removed note | attorney | [T182 — DRAFT for attorney review. The wording of the notice shown in the App is in legale/musica-voce.md section 1; Apple guideline 5.2 is discussed in section 2 of that file (the text of 5.2 was only read in summary and must be checked on Apple's page).] |
| 20 | 4B. Music from your Files | removed note | Tommaso, attorney | [TO BE CONFIRMED — exact text, button and how often it is shown (product decision); attorney: does the notice have legal weight? — legale/musica-voce.md question 1.] |
| 21 | 4B. Music from your Files | removed note | attorney | [Attorney: does the App need a copyright-complaint procedure or a designated agent under DMCA section 512 when it does not host the exported file? — legale/musica-voce.md question 3.] |
| 22 | 4B. Music from your Files | removed note | attorney | [TO BE CONFIRMED — attorney to decide whether to keep the indemnity; see section 11.] |
| 23 | 4B. Music from your Files | left in the text | Tommaso | [TO BE CONFIRMED — warn you, limit features, or close your account (section 7)] |
| 24 | 4C. Voice-over script (dubbing text with timings) | removed note | attorney, dev | [T182 — DRAFT for attorney review. Facts: design/redesign/doppiaggio/scheda.md (T131): the engine writes a text with times, e.g. [0:07.4] text, tied to the version of the montage; the App shows it next to the video, with a teleprompter mode, a Copy function and "Record voice". The code was not read in this ticket: every fact below is [TO BE CONFIRMED] with dev.] |
| 25 | 4C. Voice-over script (dubbing text with timings) | removed note | Tommaso | [TO BE CONFIRMED — same open point as section 4: this is a promise about us and not about our AI providers.] |
| 26 | 4C. Voice-over script (dubbing text with timings) | removed note | attorney | [Attorney: ownership and copyright of text written by AI; indemnity; whether the sentence "we do not claim ownership" is wanted — legale/musica-voce.md question 4 is related.] |
| 27 | 4C. Voice-over script (dubbing text with timings) | left in the text | Tommaso | [TO BE CONFIRMED — the "Undo" toast in the mockup] |
| 28 | 4D. Adding clips to a montage, Reel and Story | removed note | Tommaso, attorney, dev | [T182 — DRAFT for attorney review. Short clause only: the product facts were not read in the code in this ticket. TO BE CONFIRMED — with dev for every point.] |
| 29 | 4D. Adding clips to a montage, Reel and Story | removed note | Tommaso | [TO BE CONFIRMED — whether the App asks again for each addition, or once per project; whether adding a clip uses an AI video of your plan or of a pack (sections 6 and 6C).] |
| 30 | 4D. Adding clips to a montage, Reel and Story | removed note | Tommaso | [TO BE CONFIRMED — product facts: formats, lengths and whether a Story uses an AI video credit.] |
| 31 | 4E. Publishing to social platforms (not offered) | removed note | attorney | [T1706 — DRAFT for attorney review. The publishing, scan and results features were taken out of the app (T1679, T1680, T1681). The privacy side is the Privacy Policy, section 24.] |
| 32 | 4F. Designs you share with the library | removed note | attorney | [TO BE CONFIRMED — attorney: scope and length of this licence, and what happens to a design when the account is deleted.] |
| 33 | 5. AI-generated edits | removed note | Tommaso | [T829 — docs/auto-edit-ai.md:8-14; prove/T780/README.md:45-50. TO BE CONFIRMED — the names of the AI providers to list at launch.] |
| 34 | 6. Free trial, paid plans and limits | removed note | Tommaso, dev | [Drafting note: decision of Tommaso, 08/12/2026 (T1629-T1634), which replaces the earlier model of a free trial and paid plans only: editing by hand and exporting a project made by hand are free, with no limit and without a plan; the AI features are sold in the plans. Trial length, plan names, prices and videos per plan are provisional and live in one config file in the app; Tommaso decides them. Every such number below is therefore [TO BE CONFIRMED] and must be copied from that config file, never invented here. Checked in the code on 09/12/2026 (T1739): the App has plans, a trial, a paywall and packs (src/config/pricing.ts, src/billing/, src/screens/paywall.tsx); a project made by hand is exported without any limit check and is not counted (src/billing/manual-export.ts), while a project edited with the AI (AI montage or AI chat) still goes through the trial and plan limit when it is exported (src/screens/export.tsx). The paragraphs below describe that. The limits in the table are real today and do not depend on a plan.] |
| 35 | 6. Free trial, paid plans and limits | removed note | Tommaso | [TO BE CONFIRMED — the list of AI features must match the app and the paywall (Privacy Policy, section 2, "Purchases and AI limits"); check this paragraph against them before publication.] |
| 36 | 6. Free trial, paid plans and limits | removed note | Tommaso | [TO BE CONFIRMED — Tommaso: what exactly the trial includes and whether a new user can get a second trial.] |
| 37 | 6. Free trial, paid plans and limits | removed note | Tommaso, dev | [TO BE CONFIRMED — whether anything else differs: in the code today the two plans differ only in price and AI videos (src/config/pricing.ts), so "higher plans unlock more features" cannot be published until a feature is really tied to a plan.] |
| 38 | 6. Free trial, paid plans and limits | removed note | attorney, dev | [T687 — DRAFT for attorney review. Facts read in the code on 28/11/2026 and checked again on 09/12/2026; see legale/NOTE.md.] |
| 39 | 6. Free trial, paid plans and limits | removed note | Tommaso, dev | [TO BE CONFIRMED — with Tommaso: 10 and 40 are the numbers in the code today and the code marks them provisional.] |
| 40 | 6. Free trial, paid plans and limits | removed note | Tommaso | [TO BE CONFIRMED — Tommaso: today the limit is applied twice, to AI montages on the server and to the exports of AI projects on the phone; confirm that this is the intended rule before publication.] |
| 41 | 6. Free trial, paid plans and limits | removed note | Tommaso | [TO BE CONFIRMED — with Tommaso: the number the 30% is worked out on.] |
| 42 | 6. Free trial, paid plans and limits | removed note | Tommaso | [TO BE CONFIRMED — with Tommaso: the server stops the AI for cost only with AI_CAP_ENFORCED on, and that counter starts again on the 1st of each calendar month (UTC).] |
| 43 | 6. Free trial, paid plans and limits | removed note | Tommaso, attorney | [Drafting note: the paid plans and the trial are provisional (see above). Prices will be shown in the App before purchase and paid through Apple (App Store); sections 8 and 9 cover billing, auto-renewal, cancellation, refunds as handled by Apple, and a price-change clause. Update Privacy Policy "Purchases" and "Sharing" at the same time. Attorney to review the US auto-renewal rules (including California's Automatic Renewal Law) and Apple's subscription rules.] |
| 44 | 6. Free trial, paid plans and limits | removed note | Tommaso, dev | [TO BE CONFIRMED — Tommaso: this is what the code does today (src/billing/limits.ts, endCardFor), for projects made by hand too; decide whether the card stays now that exporting by hand is free.] |
| 45 | 6. Free trial, paid plans and limits | removed note | Tommaso, attorney | [TO BE CONFIRMED — notice period; attorney to review fairness of changes to paid plans.] |
| 46 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED] |
| 47 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED — provisional 7 days] |
| 48 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED] |
| 49 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED — name, e.g. base plan] |
| 50 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED — provisional about US$10 per month] |
| 51 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED — X videos] |
| 52 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED] |
| 53 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED — higher plan(s)] |
| 54 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED] |
| 55 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED — more videos] |
| 56 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED — unlocked features] |
| 57 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED] |
| 58 | 6. Free trial, paid plans and limits | left in the text | Tommaso | [TO BE CONFIRMED] |
| 59 | 6C. Video packs | removed note | Tommaso, attorney, dev | [T1641 — DRAFT: attorney to review. Added 21/11/2026; sources, Apple rules and questions Q1–Q6 in legale/pacchetti-video.md. Sections 6A (credits) and 6B (monthly AI limit) are still drafts in legale/novita-abbonamenti-brand.md and legale/tetto-ai.md; final order 6 → 6A → 6B → 6C → 7. Packs are in the App today: Plan & credits and the "AI running low" and "AI is paused" notes open the "Add videos" sheet (src/screens/pack-sheet.tsx, src/billing/packs.ts; B318, checked on 2026-12-08). Packs do not expire (see the expiry point below).] |
| 60 | 6C. Video packs | removed note | attorney | [TO BE REVIEWED — Q1.] |
| 61 | 6C. Video packs | removed note | attorney | [TO BE REVIEWED — Q1] |
| 62 | 6C. Video packs | removed note | attorney, dev | [TO BE CONFIRMED — with dev; TO BE REVIEWED — Q3.] |
| 63 | 6C. Video packs | removed note | Tommaso, attorney | [TO BE CONFIRMED — product rule; TO BE REVIEWED — Q2.] |
| 64 | 7. Acceptable use | removed note | attorney | [Attorney to adapt this list to App Store Review Guideline 1.1/1.2 and to Google Play policy on user-generated content, if relevant to the App; today the App has no feed or public sharing, so content is shared only through the iOS share sheet.] |
| 65 | 7. Acceptable use | removed note | attorney | [Attorney to align with the termination, disclaimer and limitation-of-liability sections (11 and 12).] |
| 66 | 7. Acceptable use | left in the text | Tommaso | [TO BE CONFIRMED — warn you, limit features, suspend or close your account, and where the law requires remove content or report it to the authorities] |
| 67 | 8. Free trial and subscriptions | removed note | Tommaso | [TO BE CONFIRMED — list of plan benefits, matching section 6 and the paywall text] |
| 68 | 8. Free trial and subscriptions | removed note | attorney | [TO BE CONFIRMED — attorney to check Apple's introductory-offer rules and state auto-renewal laws, including California's Automatic Renewal Law, for the clear disclosure of the trial-to-paid conversion.] |
| 69 | 8. Free trial and subscriptions | removed note | Tommaso | [TO BE CONFIRMED — exact button name and screen, for example Settings or the paywall] |
| 70 | 8. Free trial and subscriptions | removed note | Tommaso, attorney | [TO BE CONFIRMED — notice period; attorney to check Apple's price-increase rules and state auto-renewal laws, including California's Automatic Renewal Law.] |
| 71 | 8. Free trial and subscriptions | removed note | Tommaso | [TO BE CONFIRMED — T172 text; TO BE VERIFIED — the list of items Apple 3.1.2 requires, read from a summary in T902, check it on Apple's page] |
| 72 | 8. Free trial and subscriptions | removed note | attorney | [TO BE REVIEWED — attorney: is this priority rule wise?] |
| 73 | 8. Free trial and subscriptions | removed note | Tommaso | [TO BE VERIFIED — Apple's behavior; same open point as section 8A] |
| 74 | 8. Free trial and subscriptions | removed note | attorney | [Attorney: disclosure rules for trial-to-paid conversion, including California's Automatic Renewal Law and the FTC rules — already asked in the notes above.] |
| 75 | 8. Free trial and subscriptions | left in the text | Tommaso | [TO BE CONFIRMED] |
| 76 | 8. Free trial and subscriptions | left in the text | Tommaso | [TO BE CONFIRMED — names; for example monthly and yearly] |
| 77 | 8. Free trial and subscriptions | left in the text | Tommaso | [TO BE CONFIRMED — amount and currency per period; provisional base plan about US$10 per month] |
| 78 | 8. Free trial and subscriptions | left in the text | Tommaso | [TO BE CONFIRMED] |
| 79 | 8. Free trial and subscriptions | left in the text | Tommaso | [TO BE CONFIRMED — trial length, provisional 7 days.] |
| 80 | 8. Free trial and subscriptions | left in the text | Tommaso | [TO BE CONFIRMED — whether the plans work with Apple Family Sharing and on all your iOS devices using the same Apple ID.] |
| 81 | 8A. Offer codes and free trials | removed note | Tommaso, attorney, dev | [Drafting note (ticket T755, 2026-11-11): DRAFT for attorney review, not legal advice. Chosen path: Apple Offer Codes only, redeemed through Apple's own redemption sheet or link; the App has no code-entry field of its own. Sources: ricerca/codici-sconto.md and legale/domande-avvocato-codici.md (questions Q1–Q9). Apple's rules were read from summaries, not from the full pages, so every sentence that depends on them carries [TO BE VERIFIED]. Applies only if and when the paywall and offer codes ship; today the App has none. Web codes, gift sales and discounts on the in-app price are not covered and not planned.] |
| 82 | 8A. Offer codes and free trials | left in the text | Tommaso | [TO BE VERIFIED — the types of offer Apple allows (free, pay as you go, pay up front) are read from a summary of Apple's help page.] |
| 83 | 8A. Offer codes and free trials | left in the text | Tommaso | [TO BE VERIFIED — name and place of the redeem button; the redemption screen of Apple may show errors in the iOS Sandbox that do not appear for real users.] |
| 84 | 8A. Offer codes and free trials | left in the text | Tommaso | [TO BE VERIFIED — Apple's expiry limits (for example a maximum of six months for one-time codes) and the rule that offers cannot be edited are read from a summary and may change.] |
| 85 | 8A. Offer codes and free trials | left in the text | Tommaso, attorney | [TO BE VERIFIED — whether Apple always shows the price that applies after the offer on its redemption screen; attorney to check the disclosure rules for California's Automatic Renewal Law and the FTC (question Q5).] |
| 86 | 8A. Offer codes and free trials | left in the text | Tommaso | [TO BE VERIFIED — whether you keep access until the free period ends; this is Apple's behavior and must be checked before we state it.] |
| 87 | 8A. Offer codes and free trials | left in the text | dev | [TO BE VERIFIED — how Apple treats a code redeemed during or after an introductory free trial; the rules are set by Apple and by the eligibility we choose.] |
| 88 | 8A. Offer codes and free trials | left in the text | Tommaso | [TO BE VERIFIED — whether such limits can be enforced by us for Apple codes, and the wording for creator partners (questions Q4 and Q6).] |
| 89 | 8A. Offer codes and free trials | left in the text | attorney | [TO BE VERIFIED — Apple may not let us cancel a redemption that has already happened; refunds and subscription changes are decided by Apple (section 9). Attorney to check the fairness of ending access without a refund.] |
| 90 | 8A. Offer codes and free trials | left in the text | dev | [TO BE VERIFIED — this assumes all codes are redeemed through Apple; it would not hold for a future web code.] |
| 91 | 8A. Offer codes and free trials | left in the text | Tommaso | [TO BE VERIFIED] |
| 92 | 8A. Offer codes and free trials | left in the text | Tommaso | [TO BE VERIFIED — what Apple actually sends the App and any subscription provider we use; must match the Privacy Policy before publishing (question Q6).] |
| 93 | 9. Refunds | removed note | attorney | [TO BE CONFIRMED — attorney to check consumer-law refund and cooling-off rights in the states where the App is offered; "no refund unless Apple grants it" is the intended position.] |
| 94 | 10. Third-party services and licenses | removed note | attorney | [Attorney to confirm this wording against Apple's Licensed Application End User License Agreement (minimum terms) and decide whether to use Apple's standard EULA instead of a custom one.] |
| 95 | 10. Third-party services and licenses | removed note | Tommaso, attorney | [TO BE CONFIRMED with Tommaso and the attorney — which providers are named; T829.] |
| 96 | 10. Third-party services and licenses | removed note | attorney | [Attorney to confirm.] |
| 97 | 10. Third-party services and licenses | removed note | attorney | [T1485 — draft; attorney to confirm whether a mention in the Terms is needed at all, or whether the privacy policy alone is enough.] |
| 98 | 10A. Music included in the App | removed note | attorney | [T1547 — DRAFT for attorney review. Facts, the 5 "Music requirements (T43)" and the evidence that the audio is generated in-house are in legale/musica-inclusa.md. Licence model still to be chosen (CC0 or our own copyright licensed here): if the tracks ship under CC0, the sentence "you may not redistribute them as music files" is not true and must be rewritten as a description of the App's features.] |
| 99 | 10A. Music included in the App | removed note | attorney | [Attorney: confirm that this grant is wide enough for monetized posts on TikTok, Instagram and YouTube, and whether it must name those platforms.] |
| 100 | 10A. Music included in the App | removed note | attorney | [Attorney: is this restriction enforceable and consistent with the grant above? If the tracks are released under CC0 it must be removed — see the note at the top of this section.] |
| 101 | 10A. Music included in the App | removed note | attorney | [Attorney: confirm this is the right level of promise after Apple guideline 5.2, and that it does not read as legal advice.] |
| 102 | 10A. Music included in the App | removed note | attorney | [Attorney: confirm the last sentence — the licence must stay valid for videos already exported when a track is removed.] |
| 103 | 11. Disclaimers and limitation of liability | removed note | attorney | [Attorney to review this whole section: enforceability depends on the state, and some states do not allow some exclusions or limits.] |
| 104 | 11. Disclaimers and limitation of liability | removed note | attorney | [TO BE CONFIRMED — attorney to decide whether to keep this indemnity for a consumer app; it may be unenforceable or unwise for minors.] |
| 105 | 11. Disclaimers and limitation of liability | left in the text | Tommaso | [TO BE CONFIRMED — fixed amount, for example US$50] |
| 106 | 12. Termination | removed note | Tommaso | [TO BE CONFIRMED — notice before suspension (for example "where possible, with notice"), and whether a paid period is refunded when we end access without your fault; refunds in any case go through Apple (section 9).] |
| 107 | 12. Termination | removed note | Tommaso | [TO BE CONFIRMED — deletion time after termination] |
| 108 | 12A. Deleting your account and cancelling your subscription | removed note | attorney, dev | [T182 — DRAFT for attorney review. Facts: sections 2, 8, 9 and 12 of these Terms; Privacy Policy section 7 and legale/richieste-dati.md (deletion requests). Apple requires an in-app way to delete an account whenever accounts can be created (guideline 5.1.1(v), read in earlier tickets; TO BE VERIFIED). Screen path read in src/screens/settings.tsx (B296b).] |
| 109 | 12A. Deleting your account and cancelling your subscription | removed note | attorney, dev | [Checked on 10/12/2026: the recording and the voice-over script are files inside the project folder (src/timeline/types.ts:396-411; src/voiceover-script/store.ts:1,29-31), so deleting the projects removes them. TO BE CONFIRMED — attorney: the database backups and how long they stay (Privacy Policy, section 7 and T995 question B1).] |
| 110 | 12A. Deleting your account and cancelling your subscription | removed note | attorney | [TO BE CONFIRMED — whether the App shows this warning on the delete screen and whether the App can send the user straight to Apple's subscription screen; Apple rule 5.1.1(v) — TO BE VERIFIED the exact wording. Attorney: is this notice enough, or must the App check the status of the subscription before the deletion?] |
| 111 | 12A. Deleting your account and cancelling your subscription | removed note | attorney | [TO BE CONFIRMED — this must be said on the delete screen before the final tap; TO BE REVIEWED — Q1 in legale/pacchetti-video.md.] |
| 112 | 12A. Deleting your account and cancelling your subscription | removed note | Tommaso | [TO BE CONFIRMED — whether the App revokes the Apple sign-in token on deletion; legale/apple-faceid-privacy.md.] |
| 113 | 12A. Deleting your account and cancelling your subscription | removed note | Tommaso | [TO BE CONFIRMED — Apple gives a trial once per Apple ID for a subscription group, section 8] |
| 114 | 12A. Deleting your account and cancelling your subscription | removed note | Tommaso | [TO BE CONFIRMED — whether paid time is refunded; refunds go through Apple, section 9.] |
| 115 | 12A. Deleting your account and cancelling your subscription | left in the text | Tommaso | [TO BE CONFIRMED — privacy email] |
| 116 | 12A. Deleting your account and cancelling your subscription | left in the text | Tommaso | [TO BE CONFIRMED — period and what is kept] |
| 117 | 13. Governing law and disputes | removed note | Tommaso, attorney | [Attorney to design this whole section. The ticket's intended base is: state law and court of a US state chosen by the company. Arbitration and class-action waiver are options, not decided.] |
| 118 | 13. Governing law and disputes | removed note | Tommaso | [TO BE CONFIRMED — if the company is not in the US, say which law and court apply and whether a US consumer keeps the protection of the law of the state where they live.] |
| 119 | 13. Governing law and disputes | removed note | Tommaso | [TO BE CONFIRMED.] |
| 120 | 13. Governing law and disputes | removed note | attorney | [TO BE CONFIRMED — alternative: binding individual arbitration with class-action waiver and an opt-out period; only with the attorney's advice.] |
| 121 | 13. Governing law and disputes | left in the text | Tommaso | [TO BE CONFIRMED — state, for example Delaware or California] |
| 122 | 13. Governing law and disputes | left in the text | Tommaso | [TO BE CONFIRMED — county and state] |
| 123 | 13. Governing law and disputes | left in the text | attorney | [TO BE CONFIRMED — whether to shorten the time to bring a claim (for example one year); attorney to check that the state allows it.] |
| 124 | 14. Changes to the Terms | left in the text | Tommaso | [TO BE CONFIRMED — and by email if the App has accounts] |
| 125 | 14. Changes to the Terms | left in the text | Tommaso | [TO BE CONFIRMED — notice period, for example 30 days] |
| 126 | 15. Contact | removed note | attorney, dev | [Attorney to check whether a notice for California users on how to contact the Complaint Assistance Unit of the California Department of Consumer Affairs (Civil Code §1789.3) is needed, and whether a US contact is required.] |
| 127 | 15. Contact | left in the text | Tommaso | [TO BE CONFIRMED — legal entity name] |
| 128 | 15. Contact | left in the text | Tommaso | [TO BE CONFIRMED] |
| 129 | 15. Contact | left in the text | Tommaso | [TO BE CONFIRMED — support email] |
| 130 | 15. Contact | left in the text | Tommaso | [TO BE CONFIRMED — privacy email address, as in Privacy Policy, section 12] |
| 131 | Open points before publication | removed section | Tommaso | T829 (12/11/2026): sections 4, 5, 10, 11 and 12 now name the montage service (the "automatic edit" on our server). Retention and deletion of the copies were aligned by T995 (13/11/2026, DRAFT: deletion promptly, 14 days from the upload). Still open there: the AI providers to name, and the promise about training. |
| 132 | Open points before publication | removed section | attorney | T1547 (08/12/2026): section 10A (the three music tracks included in the App) is a draft. It depends on one decision: the tracks stay under CC0 (as app/assets/music/LICENSES.md proposes) or under our own copyright licensed here. If they stay CC0, the "you may not redistribute them as music files" sentence must be removed. Facts, the 5 requirements, the pros and cons and the questions for the attorney are in legale/musica-inclusa.md. |
| 133 | Open points before publication | removed section | Tommaso | All items marked [TO BE CONFIRMED] above. Main ones: legal entity, address, support and privacy emails (sections 15, privacy 1 and 12); effective date; minimum age and parental consent (1); trial length, plan names, prices, videos per plan per month, periods, Family Sharing and "Restore Purchases" (6, 8); watermark on trial exports, if any (6); all [TO BE VERIFIED] items in section 8A (offer codes, Apple's rules; questions Q1–Q9 in legale/domande-avvocato-codici.md); AI provider and notice (5); governing law, court, arbitration (13); liability cap and indemnity (11); notice for changes (14); clause 4E, which now only says that the App does not publish for you (T1706). |

## Removed outside the working notes (check that no legal sentence is lost)

- privacy.html: section or block: 20. Questions for the attorney (Part B)
- privacy.html: section or block: Sources in the code
- privacy.html: section or block: Open points before publication
- privacy.html: section or block: Open questions for the attorney about the email provider
- privacy.html: question for the attorney: Open question for the attorney: use of Cloudflare's Free plan for a commercial website (its Self-Serve Agreement has no general ban on commercial use but bars collecting credit-card information on Free sites, which we do not do — [TO VERIFY]).
- privacy.html: planning note: (SPEC plans Google Gemini)
- privacy.html: pointer to an internal document: What the copy contains and how we make it: legale/richieste-dati.md.
- privacy.html: pointer to an internal document: How we handle these requests: legale/richieste-dati.md, section 7.
- privacy.html: internal document after 'and': and legale/consenso-mail.md
- privacy.html: code reference in brackets: (DELETE /me)
- privacy.html: code reference in brackets: (src/ai/motoreRun.ts:62-85; docs/auto-edit-ai.md:10,13)
- privacy.html: code reference in brackets: (src/ai/consent.ts)
- privacy.html: code reference in brackets: (DELETE /me)
- privacy.html: code reference in brackets: (DELETE /me)
- privacy.html: code reference in brackets: (DELETE /me)
- privacy.html: decision maker in an option label: , only if Tommaso chooses it
- terms.html: section or block: Open points before publication
- terms.html: table column: source in code
- terms.html: planning file: (the SPEC mentions "N montages per day, configurable" for the planned AI step: SPEC.md:55)
