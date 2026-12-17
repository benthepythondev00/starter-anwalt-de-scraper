# Anwalt.de Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public Apify Store listings and the live Actor run output.

## Product facts

- Actor: `benthepythondev/anwalt-de-scraper` (id `TTswceWAOotpPWkvl`), page https://apify.com/benthepythondev/anwalt-de-scraper
- Live title: "⚖️ Anwalt.de Scraper - German Lawyer Leads & Contacts"
- Actor stats from the live API on 2026-12-17 before this job's sample run: 204 total runs, 3 total users, 1 user in the last 30 days, 0 ratings, 0 reviews, 0 bookmarks, 10 total builds. Public run stats for the last 30 days showed 1 SUCCEEDED run. The Store markdown line is "3 total users, 1 monthly users, 100.0% runs succeeded, 0 bookmarks" and "No ratings yet".
- Default run options from the live API: build `latest`, timeout 3600 seconds, memory 4096 MB. The package `actor.json` declares `minMemoryMbytes: 256`; the starter sends `memory=512` so `apify-actor-start` is charged once.
- Latest tagged build is `1.0.10` (`240t8LDbC9iQf3uIH`), finished 2026-11-01T16:58:14.165Z, SUCCEEDED. Previous build: `1.0.9` (`cqTjmLCupAlAjgrFW`), finished 2026-09-04T05:54:22.212Z.
- Package layout: this Actor uses the older root layout with `.actor/actor.json`, `.actor/Dockerfile` and `README.md` at the package root. `actor.json` pointed `readme` at `./README.md`, which resolves to `.actor/README.md` and does not exist; it is changed to `../README.md`, matching the working `jameda-scraper` package. `dockerfile` stays `./Dockerfile`.
- Input schema: `city` (default and prefill `Berlin`), `practiceArea` (default and prefill `familienrecht`), `specialistOnly` (default false), `startUrls` (string list), `fetchDetails` (default false), `maxResults` (integer 0 to 5000, default and prefill 3), `delaySeconds` (0.5 to 10, default 1.5) and `proxyConfiguration` (default Apify residential proxy in country `DE`); `required` is empty.
- Output: one row per lawyer with `slug`, `url`, `title`, `name`, `is_specialist`, `law_firm`, `address`, `phone`, `practice_areas`, `rating`, `review_count`, `distance_km`, `last_review_excerpt`, `search_city`, `search_practice_area` and `scraped_at`, plus `email`, `website`, `bio`, `all_practice_areas` and `languages` only when `fetchDetails: true` and the profile publicly lists them.
- Live sample run used for the example rows: run `pZgcwNRNrLzt8KzGB`, dataset `URkCEHzB0nyr5Sf4a`, started 2026-12-17T11:35:08.739Z, finished 2026-12-17T11:35:49.663Z, build `240t8LDbC9iQf3uIH` (`1.0.10`), SUCCEEDED, 3 rows for the default `city: Berlin`, `practiceArea: familienrecht` input with `memory=256` and `maxTotalChargeUsd=0.07505`. Charged events were 1 `apify-actor-start` and 3 `apify-default-dataset-item`.
- Store markdown twin on 2026-12-17 reports "from $20.00 / 1,000 lawyers", "3 total users, 1 monthly users, 100.0% runs succeeded, 0 bookmarks" and "No ratings yet".

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.025 | $0.0225 | $0.02125 | $0.02 | $0.01875 | $0.0175 |

The Free plan price is $25.00 per 1,000 lawyers. The Store page offer "from $20.00 / 1,000 lawyers" is the Gold plan rate; Platinum and Diamond are lower. The tiered pricing started 2026-08-02; an earlier flat pricing info from 2026-05-28 charged $0.00005 per start event and $0.025 per lawyer. The start event is charged once per GB of memory with a minimum of one event, so `memory=512` charges one start event and the live `4096` default would charge four.

## Source behavior verified from `anwalt-de-scraper/src/main.py`

- Reads `city`, `practiceArea`, `specialistOnly`, `startUrls`, `fetchDetails`, `maxResults`, `delaySeconds` and `proxyConfiguration`. Values are stripped; blank city or practice area becomes `None`. `startUrls` accepts strings or objects with a `url` key and overrides the generated search URL.
- Builds `/anwaelte?ort={city}&rechtsgebiet={practiceArea.lower()}&fachanwalt=1&seite={page}` when `startUrls` is empty. For each start URL it fetches page 1, parses lawyer cards and paginates by incrementing `seite` up to 50 pages.
- Uses `curl-cffi` with a random browser impersonation profile from `chrome131`, `chrome124`, `chrome120`, `safari17_2_ios` and `edge101`. It requests the anwalt.de homepage first to acquire cookies, sets German `Accept-Language` and navigation headers, and applies the configured proxy to both HTTP and HTTPS.
- `parse_lawyer_card` anchors on `a[href^="/"]`, accepts slugs matching `^/[a-z][\w-]+$`, requires an `Anwaltsprofil`, `Rechtsanwalt` or `Fachanwalt` marker, derives the name by capitalizing slug parts, and heuristically parses firm, address, phone, practice areas, rating, review count, distance and last review excerpt. `practice_areas` is capped at 8.
- `fetchDetails: true` sleeps `delaySeconds` before each profile request and calls `extract_detail_data`, which adds `email` from `mailto:` links, external `website`, `bio` up to 4000 characters, `all_practice_areas` and `languages` when the matching profile selectors are present.
- `maxResults` is read as `int(actor_input.get("maxResults") or 100)`. A schema value of `0` therefore falls back to 100 rows, not an unlimited run. The pagination loop also stops when `kept >= max_results`, when a page has no lawyer cards, or after 50 pages.
- A failed fetch rotates the residential session once and retries; if it still fails, the Actor increments its error stat and stops that start URL. A run can finish SUCCEEDED with fewer rows than `maxResults`. The current source does not push a `no_results` sentinel row; the starter still filters one defensively.
- The Actor logs stats and writes a `STATS` key-value record with `pages_fetched`, `lawyers_found`, `details_fetched`, `errors` and `proxy_rotations`. It does not republish full reviews, does not use a headless browser and does not log into anwalt.de.

## Observed fields on the live sample run

- Row 1: `slug` `karina-tischler`, `url` `https://www.anwalt.de/karina-tischler`, `title` `Rechtsanwalt`, `name` `Karina Tischler`, `is_specialist` false, `law_firm` `Rechtsanwaltskanzlei Tischler`, `address` null, `phone` `+498951469945`, `practice_areas` `["Strafrecht", "Migrationsrecht"]`, `rating` 5, `review_count` 2, `distance_km` 640.48962513387, `last_review_excerpt` null, `search_city` `Berlin`, `search_practice_area` `familienrecht`. Starter derives `profile_key` `karina-tischler`, `primary_practice_area` `Strafrecht`, `phone_digits` `498951469945`, `rating_band` `high`, `has_phone` true, `has_address` false, `postal_code` null.
- Row 2: `slug` `isabel-fritsch`, `title` `Fachanwalt`, `name` `Isabel Fritsch`, `is_specialist` true, `law_firm` null, `address` `Ingolstädter Str. 22, 86633 Neuburg an der Donau`, `phone` `+49843164110`, `practice_areas` `["Erbrecht", "Zwangsvollstreckungsrecht", "Zivilprozessrecht", "Unterhaltsrecht"]`, `rating` 5, `review_count` 24, `distance_km` 571.09980873454. Starter derives `postal_code` `86633`.
- Row 3: `slug` `kanzleibuchholz`, `title` `Fachanwalt`, `name` `Kanzleibuchholz`, `is_specialist` true, `law_firm` `Kanzlei Jan Buchholz`, `address` `12353 Berlin`, `phone` `+49306043236`, `practice_areas` `["Verkehrsrecht", "Strafrecht", "Versicherungsrecht", "Schadensersatzrecht & Schmerzensgeldrecht", "Ordnungswidrigkeitenrecht", "Migrationsrecht"]`, `rating` 4.9, `review_count` 296, `distance_km` 244.58875393235. Starter derives `postal_code` `12353`.
- Run totals for the sample: 3 records, 3 unique profiles, 2 specialists, 3 with phone, 2 with address, 0 with email or website, 3 with rating, 0 with details, average rating 4.97, 322 total reviews, 2 unique firms, 1 search city, 3 rows with practice areas, top practice area `Migrationsrecht` (tied with `Strafrecht` at 2 rows, alphabetical tie break).

## Live upstream probes (2026-12-17)

- `https://apify.com/benthepythondev/anwalt-de-scraper`, its `.md` twin and `/api/openapi` endpoint answered HTTP 200; `https://apify.com/benthepythondev` answered HTTP 200.
- `https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items`, `https://docs.apify.com/actors/monetize/pay-per-event` and `https://console.apify.com/settings/integrations` answered HTTP 200.
- Related same-publisher Actors that answered HTTP 200 and are linked in the README: `jameda-scraper`, `business-contact-scraper`, `gelbe-seiten-scraper` and `smart-email-finder-verifier`.
- Competitor Store pages that answered HTTP 200: `iiphantom/brak-german-lawyers-scraper`, `skdatalabs/anwaltauskunft-de-german-lawyers-scraper`, `scrapers_lat/germany-lawyers-brak-scraper`, `scrapersdelight/brav-rechtsanwaltsregister-scraper`, `jungle_synthesizer/bravsearch-brak-de-lawyer-register-scraper`, `plowdata/gelbe-seiten` and `winningsolutions/german-imprint-scraper`.
- The Actor page, the `.md` twin, the OpenAPI endpoint, the build `1.0.10`, the sample run and the source files were also read through the authenticated Apify API; local `anwalt-de-scraper` files matched the deployed source.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store searches for `anwalt`, `rechtsanwalt` and `german lawyers` returned a small, low-adoption category of German lawyer register scrapers. Prices are live pay-per-event rates on the Free plan unless noted, user counts are from the Store markdown pages, and ratings come from the live API.

| Actor | Monthly (total) users | Rating | Price | Notes |
| --- | --- | --- | --- | --- |
| [benthepythondev/anwalt-de-scraper](https://apify.com/benthepythondev/anwalt-de-scraper) | 1 (3) | No ratings | $25.00 / 1,000 lawyers Free, from $20.00 on Gold | Our Actor; anwalt.de directory with optional profiles; 204 runs, 100.0% runs succeeded |
| [iiphantom/brak-german-lawyers-scraper](https://apify.com/iiphantom/brak-german-lawyers-scraper) | 1 (2) | No ratings | $4.00 / 1,000 lawyer records | BRAK/BRAV public register; description states "Honest ~100-hit soft cap; narrow filters required"; 50 runs, 100.0% succeeded |
| [skdatalabs/anwaltauskunft-de-german-lawyers-scraper](https://apify.com/skdatalabs/anwaltauskunft-de-german-lawyers-scraper) | 0 (1) | No ratings | from $4.50 / 1,000 lawyer profiles | anwaltauskunft.de (DAV) with emails, phones, websites, Fachanwalt titles and GPS; 8 runs, 0.0% runs succeeded on the Store page |
| [scrapers_lat/germany-lawyers-brak-scraper](https://apify.com/scrapers_lat/germany-lawyers-brak-scraper) | 0 (4) | No ratings | from $17.00 / 1,000 results | BRAK/BRAV with email, phone, mobile, website, Kammer and admission date; optional AI profile summary $0.012 and AI lead score $0.015; 149 runs, 100.0% succeeded |
| [scrapersdelight/brav-rechtsanwaltsregister-scraper](https://apify.com/scrapersdelight/brav-rechtsanwaltsregister-scraper) | 1 (2) | No ratings | $18.00 / 1,000 register entries, no start fee | BRAK register with email, phone, beA SAFE-ID, Kammer and branch offices; deduplicated by beA SAFE-ID; 61 runs, 100.0% succeeded |
| [jungle_synthesizer/bravsearch-brak-de-lawyer-register-scraper](https://apify.com/jungle_synthesizer/bravsearch-brak-de-lawyer-register-scraper) | 1 (1) | No ratings | from $0.80 / 1,000 records scraped plus $0.10 Actor Start | BRAK bravsearch register with name, firm, address, chamber and admission date; 45 runs, 100.0% succeeded |
| [plowdata/gelbe-seiten](https://apify.com/plowdata/gelbe-seiten) | 19 (480) | 5.00 from 8 ratings | from $1.35 / 1,000 results | Adjacent German business directory scraper; 25 bookmarks, 100.0% succeeded |
| [winningsolutions/german-imprint-scraper](https://apify.com/winningsolutions/german-imprint-scraper) | 62 (478) | 5.00 from 5 ratings | from $3.90 / 1,000 successful data extractions | Adjacent German Impressum lead scraper; 13 bookmarks, 100.0% succeeded |

Our Actor had 1 monthly user and 3 total users on 2026-12-17 and is priced at $25.00 per 1,000 lawyers on Free (from $20.00 on Gold). Register alternatives charge between $0.80 and $18.00 per 1,000 entries, but they scrape BRAK or anwaltauskunft.de rather than anwalt.de, and most have no written reviews and very little usage. The anwalt.de directory has a different data shape: profile cards with practice areas, ratings, review counts and optional public emails and websites, so a starter that makes the first run and the exact cost obvious is a direct distribution advantage.

## Customer voice and market context

- Review by a buyer (5 stars, 2025-11-12) on Gelbe Seiten Scraper: "Everything works perfect so far" at https://apify.com/plowdata/gelbe-seiten/reviews.
- Review by a buyer (5 stars, 2025-10-13) on German Imprint Scraper & Leads Finder: "This is a super useful scraper, especially since it also validates the e-mail address. I've had great success with it. Thanks, dev!" at https://apify.com/winningsolutions/german-imprint-scraper/reviews.
- Review by a buyer (1 star, 2024-12-06) on Gelbe Seiten Scraper: "bad not working" at https://apify.com/plowdata/gelbe-seiten/reviews. Reliability is a visible failure mode in German directory scrapers, and the `0.0%` success line on the anwaltauskunft.de listing reinforces that buyers check whether a run actually returns rows.
- Apify buyer preferences recorded in the engine playbook: buyers value clean data without proxy trouble, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3 was cited in the playbook). Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- The Actor returns publicly listed lawyer profile data, including personal contact details such as names, addresses, phone numbers and optional emails. Users are data controllers and need a lawful basis under the GDPR and similar laws, should collect only the fields they need, should honor objections and opt-outs and should not send unsolicited marketing.
- The Actor does not republish full review texts; it keeps `last_review_excerpt` only when a short sentence is parsed. Respect anwalt.de's terms, robots rules and applicable law.
- This starter is an independent MIT-licensed project and is not affiliated with or endorsed by Apify or anwalt.de. It links only to Apify-native pages, the public anwalt.de site and official Apify documentation.
- Keep the run ID, dataset ID and observation time with reused rows.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-anwalt-de-scraper` returned 404 on 2026-12-17, and no `starter-anwalt-de-scraper` directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 3 total users on 2026-12-17 while six direct German lawyer scrapers compete in the same Store search. The gap is discovery, a clean first command and an honest cost ceiling rather than missing core fields.
- The default input returns three real rows and the schema accepts a city and practice-area search, specialist-only filtering, exact URLs, optional profile details and up to 5000 rows, so the starter validates and clamps the input, computes the worst-case charge, notes the build's `maxResults: 0` fallback and adds lead-quality fields plus run totals that make a first CRM or market-research export useful.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `profile_key` | Lowercase `slug`, else the last URL path segment lowercased, else null |
| `primary_practice_area` | First non-empty entry in `practice_areas`, else null |
| `practice_area_count` | Number of non-empty entries in `practice_areas` |
| `has_phone` | True when `phone` is non-empty |
| `has_address` | True when `address` is non-empty |
| `has_email` | True when `email` is non-empty |
| `has_website` | True when `website` is non-empty |
| `phone_digits` | Digits only from `phone`, else null |
| `email_domain` | Lowercase domain after the last `@` in `email`, else null |
| `website_host` | Lowercase hostname of `website`, else null |
| `postal_code` | First 5-digit German postal code in `address`, else null |
| `rating_band` | `high` at 4.5 or more, `mid` at 3.5 to 4.49, `low` below 3.5, null when not numeric |
| `search_city_key` | Lowercase `search_city`, else null |
| `search_practice_area_key` | Lowercase `search_practice_area`, else null |
| `has_details` | True when email, website, bio, all_practice_areas or languages has a value |
| `records_returned` | Rows in the run after filtering a `no_results` sentinel |
| `unique_profiles` | Distinct non-empty `profile_key` values |
| `specialist_count` | Rows where `is_specialist` is true |
| `with_phone_count` | Rows where `has_phone` is true |
| `with_address_count` | Rows where `has_address` is true |
| `with_email_count` | Rows where `has_email` is true |
| `with_website_count` | Rows where `has_website` is true |
| `with_rating_count` | Rows with a numeric rating |
| `with_details_count` | Rows where `has_details` is true |
| `avg_rating` | Mean numeric rating rounded half up to 2 decimals, else null |
| `total_reviews` | Sum of non-negative review counts |
| `unique_firms` | Distinct non-empty firm names |
| `unique_search_cities` | Distinct non-empty search city keys |
| `practice_area_rows` | Rows with at least one practice area |
| `top_practice_area` | Most frequent practice area, alphabetical tie break, else null |
