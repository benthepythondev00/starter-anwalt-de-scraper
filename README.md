# Anwalt.de Scraper Starter: Python and Node.js CLI for German Lawyer Leads

Extract German lawyer profiles from [anwalt.de](https://www.anwalt.de/) with the [Anwalt.de Scraper Apify Actor](https://apify.com/benthepythondev/anwalt-de-scraper) in one terminal command. Each output row keeps the Actor fields `slug`, `url`, `title`, `name`, `is_specialist`, `law_firm`, `address`, `phone`, `practice_areas`, `rating`, `review_count`, `distance_km`, `last_review_excerpt`, `search_city`, `search_practice_area` and `scraped_at`, plus optional `email`, `website`, `bio`, `all_practice_areas` and `languages` when `fetchDetails` is true. The starter adds deterministic lead fields `profile_key`, `primary_practice_area`, `practice_area_count`, `has_phone`, `has_address`, `has_email`, `has_website`, `phone_digits`, `email_domain`, `website_host`, `postal_code`, `rating_band`, `search_city_key`, `search_practice_area_key`, `has_details` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token; anwalt.de needs no API key, login or cookie.

The default input is `{"city": "Berlin", "practiceArea": "familienrecht", "specialistOnly": false, "fetchDetails": false, "maxResults": 3, "delaySeconds": 1.5}` with the Actor's German residential proxy configuration. On December 17, 2026 live run `pZgcwNRNrLzt8KzGB` (dataset `URkCEHzB0nyr5Sf4a`, build `1.0.10`, `240t8LDbC9iQf3uIH`) returned three rows for that input with `memory=256` and `maxTotalChargeUsd=0.07505`: Karina Tischler in Berlin (Rechtsanwalt, phone `+498951469945`, Strafrecht and Migrationsrecht, rating 5 from 2 reviews), Isabel Fritsch (Fachanwalt, address `Ingolstädter Str. 22, 86633 Neuburg an der Donau`, phone `+49843164110`, rating 5 from 24 reviews) and Kanzlei Jan Buchholz (Fachanwalt, `12353 Berlin`, phone `+49306043236`, rating 4.9 from 296 reviews). The run SUCCEEDED and charged 1 `apify-actor-start` and 3 `apify-default-dataset-item` events. The Actor paginates anwalt.de search results, parses each lawyer card, and with `fetchDetails: true` visits each profile for richer contact fields.

Last verified: December 17, 2026 against live Actor `TTswceWAOotpPWkvl`, build `1.0.10`, run `pZgcwNRNrLzt8KzGB` (3 rows, charged events 1 `apify-actor-start` and 3 `apify-default-dataset-item`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Scrape the default Berlin family-law search with Python or Node.js:

```bash
python3 python/anwalt_cli.py
node node/anwalt_cli.mjs
```

4. Pull Hamburg labour-law lawyers and write JSON plus CSV:

```bash
python3 python/anwalt_cli.py --city Hamburg --practice-area arbeitsrecht --max-results 10 --output lawyers.json --csv lawyers.csv
```

5. Fetch profile details for certified specialists only:

```bash
node node/anwalt_cli.mjs --city Berlin --practice-area familienrecht --specialist-only --fetch-details --max-results 5
```

6. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
python3 python/anwalt_cli.py --dry-run
node node/anwalt_cli.mjs --dry-run
```

Both commands print a JSON array of normalized lawyer rows. Add `--output lawyers.json` to save the full rows or `--csv lawyers.csv` to write a flat table for a spreadsheet, CRM import or join. `--start-url URL` is repeatable and sends `startUrls`, which overrides `city` and `practiceArea` inside the Actor.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~anwalt-de-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.07505&memory=512&timeout=600" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"city":"Berlin","practiceArea":"familienrecht","specialistOnly":false,"fetchDetails":false,"maxResults":3,"delaySeconds":1.5,"proxyConfiguration":{"useApifyProxy":true,"apifyProxyGroups":["RESIDENTIAL"],"apifyProxyCountry":"DE"}}'
```

For one lawyer use `maxTotalChargeUsd=0.02505`. For ten lawyers use `maxTotalChargeUsd=0.25005`. For 100 lawyers use `maxTotalChargeUsd=2.50005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/anwalt_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--city`, `--practice-area`, `--specialist-only`, repeatable `--start-url`, `--fetch-details`, `--max-results`, `--delay-seconds`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/anwalt_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap, dry-run output and CSV output |
| `examples/sample-input.json` | Ready input for the three-lawyer Berlin sample |
| `examples/sample-output.json` | Three real rows from live Actor run `pZgcwNRNrLzt8KzGB` on December 17, 2026 (dataset `URkCEHzB0nyr5Sf4a`), plus starter derived fields and run totals |
| `tests/test_starter.py` | Offline unit tests for input cleaning and clamping, zero `maxResults` cost handling, cost caps, contact and URL helpers, derived fields, run totals, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, source behavior, customer voice, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, default run options and sample run snapshot |
| `skills/anwalt-de-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| City | `--city Berlin` | `--city Berlin` | German city to search lawyers in. Default `Berlin`. Leave empty with `--city ""` for a nationwide search. |
| Practice area | `--practice-area familienrecht` | `--practice-area familienrecht` | Practice area slug lowercased before sending. Default `familienrecht`. Use `arbeitsrecht`, `strafrecht`, `mietrecht` or another anwalt.de slug, or empty for all areas. |
| Specialists only | `--specialist-only` | `--specialist-only` | Send `specialistOnly: true` to keep certified Fachanwälte. |
| Start URL | `--start-url URL` | `--start-url URL` | Direct anwalt.de search URL, repeatable. Sends `startUrls` and omits `city` and `practiceArea`. |
| Fetch details | `--fetch-details` | `--fetch-details` | Send `fetchDetails: true` to visit each profile for `email`, `website`, `bio`, `all_practice_areas` and `languages`. Slower and kinder to anwalt.de at low `maxResults`. |
| Max results | `--max-results 3` | `--max-results 3` | Lawyers to scrape, 1 to 5000. Default and schema prefill 3. `0` is accepted and sent as `0`, which build `1.0.10` treats as 100 rows. |
| Delay | `--delay-seconds 1.5` | `--delay-seconds 1.5` | Polite delay between requests, 0.5 to 10 seconds. Default 1.5. |
| Spending cap | `--max-charge 0.07505` | `--max-charge 0.07505` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 600` | `--timeout 600` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 256 to 4096. Default 512, which charges one `apify-actor-start` event. |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output lawyers.json` | `--output lawyers.json` | Write full rows to a file. |
| CSV file | `--csv lawyers.csv` | `--csv lawyers.csv` | Write the flat lawyer table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |
| Help | `--help` | `--help` | Show the options. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/anwalt_cli.py --dry-run

# Pull a Hamburg labour-law list and save JSON plus CSV
node node/anwalt_cli.mjs --city Hamburg --practice-area arbeitsrecht --max-results 10 --output lawyers.json --csv lawyers.csv

# Use exact anwalt.de search URLs instead of city and practiceArea
python3 python/anwalt_cli.py --start-url "https://www.anwalt.de/anwaelte?ort=Berlin&rechtsgebiet=familienrecht" --max-results 5

# Enrich five specialist profiles with email, website and bio
python3 python/anwalt_cli.py --city Berlin --specialist-only --fetch-details --max-results 5 --output detailed.json
```

The starter trims whitespace. `city` is sent with its capitalization, `practiceArea` is lowercased, `startUrls` values are deduplicated in input order, non-zero `maxResults` is clamped to 1 through 5000, `delaySeconds` is clamped to 0.5 through 10, and the schema's German residential proxy configuration is sent on every run so the Actor reaches anwalt.de reliably.

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `slug` | anwalt.de profile slug, for example `karina-tischler`. |
| `url` | Full profile URL, `https://www.anwalt.de/<slug>`. |
| `title` | `Rechtsanwalt` or `Fachanwalt`. |
| `name` | Lawyer or firm name derived from the profile slug. |
| `is_specialist` | True when the listing carries the Fachanwältin or Fachanwalt specialist title. |
| `law_firm` | Law firm or Kanzlei name when parsed from the card. |
| `address` | Street and German postal city when parsed; can be null on cards with missing address parts. |
| `phone` | First plausible phone number on the card. |
| `practice_areas` | Up to 8 practice areas parsed from the card. |
| `rating` | Decimal rating when the card shows one, otherwise null. |
| `review_count` | Number of reviews behind the rating when shown, otherwise null. |
| `distance_km` | Distance from the searched city when anwalt.de shows one. |
| `last_review_excerpt` | Latest review sentence when parsed; full reviews are not republished. |
| `search_city` | City from the input, or null when `startUrls` was used without a city. |
| `search_practice_area` | Practice area from the input, or null when `startUrls` was used without one. |
| `scraped_at` | ISO 8601 UTC timestamp set when the row is parsed. |
| `email` | Profile email when `fetchDetails: true` and anwalt.de exposes a `mailto:` link. |
| `website` | External website when `fetchDetails: true` and a profile links one. |
| `bio` | Profile description up to 4000 characters when `fetchDetails: true`. |
| `all_practice_areas` | Full practice-area list from the profile when `fetchDetails: true`. |
| `languages` | Profile languages when `fetchDetails: true`. |

The starter preserves every Actor field and adds deterministic fields that make exports easier to filter, validate, join and load into a CRM or dialer:

| Field | Meaning |
| --- | --- |
| `profile_key` | Lowercase profile slug, or the last URL path segment when the slug is missing. |
| `primary_practice_area` | First non-empty entry in `practice_areas`, or null. |
| `practice_area_count` | Number of non-empty entries in `practice_areas`. |
| `has_phone` | True when `phone` is a non-empty string. |
| `has_address` | True when `address` is a non-empty string. |
| `has_email` | True when `email` is a non-empty string. |
| `has_website` | True when `website` is a non-empty string. |
| `phone_digits` | Digits only from `phone`, for example `498951469945`; null when no digits exist. |
| `email_domain` | Lowercase domain after the last `@` in `email`, or null. |
| `website_host` | Lowercase hostname of `website`, for example `kanzlei-knebel.de`; null when absent or invalid. |
| `postal_code` | First 5-digit German postal code in `address`, or null. |
| `rating_band` | `high` for a rating of 4.5 or more, `mid` for 3.5 to 4.49, `low` below 3.5; null when no rating is present. |
| `search_city_key` | Lowercase `search_city`, or null. |
| `search_practice_area_key` | Lowercase `search_practice_area`, or null. |
| `has_details` | True when any detail field (`email`, `website`, `bio`, `all_practice_areas`, `languages`) has a value. |
| `records_returned` | Number of rows returned in the run after filtering any `no_results` sentinel. |
| `unique_profiles` | Distinct non-empty `profile_key` values. |
| `specialist_count` | Rows where `is_specialist` is true. |
| `with_phone_count` | Rows where `has_phone` is true. |
| `with_address_count` | Rows where `has_address` is true. |
| `with_email_count` | Rows where `has_email` is true. |
| `with_website_count` | Rows where `has_website` is true. |
| `with_rating_count` | Rows with a numeric rating. |
| `with_details_count` | Rows where `has_details` is true. |
| `avg_rating` | Mean of numeric ratings in the run rounded half up to 2 decimals, or null when no row has a rating. |
| `total_reviews` | Sum of non-negative `review_count` values in the run. |
| `unique_firms` | Distinct non-empty `law_firm` values. |
| `unique_search_cities` | Distinct non-empty `search_city_key` values. |
| `practice_area_rows` | Rows with at least one practice area. |
| `top_practice_area` | Most frequent practice area across the run; ties break alphabetically, null when none exist. |

The starter preserves every Actor field and adds derived fields rather than rewriting them. In CSV files, booleans are written as `true` or `false`, nulls as empty cells, scalar lists as `; `-joined strings and nested values as compact JSON.

## Behavior, coverage and limits

On each run the Actor takes `city`, `practiceArea`, `specialistOnly`, `startUrls`, `fetchDetails`, `maxResults`, `delaySeconds` and `proxyConfiguration`. When `startUrls` is empty it builds an anwalt.de search URL from city, practice area and the specialist flag. It opens the anwalt.de homepage first to acquire cookies, sends Chrome TLS-impersonated requests through the configured German residential proxy, paginates the result pages, parses each lawyer card and saves one row per lawyer. With `fetchDetails: true` it sleeps `delaySeconds` before each profile request and adds publicly listed email, website, bio, all practice areas and languages. The Actor stops when it reaches `maxResults`, when a page has no lawyer cards, or after 50 result pages per start URL.

Build `1.0.10` reads `maxResults` as `int(actor_input.get("maxResults") or 100)`, so the schema's `0` (documented as unlimited) behaves like 100 rows. The starter keeps `0` in the payload to match the schema and computes its charge cap for 100 rows. If a later Actor build removes that fallback, the cap still acts as a hard ceiling and stops the run at the cap instead of overspending. Any other value is clamped to 1 through 5000. The live default run options request 4096 MB of memory, which charges four `apify-actor-start` events on pay-per-event pricing; the starter requests `memory=512` so one start event is charged.

The Actor parses cards heuristically, so optional fields can be null or missing on individual rows: in the live sample, Karina Tischler had no address, Isabel Fritsch had no firm, and two rows had no review excerpt. `fetchDetails: true` is slower and makes one extra request per lawyer. The Actor returns publicly listed profile data only, does not republish full reviews, and can be blocked or rate limited by anwalt.de; when a fetch fails it rotates the residential session once and gives up on that URL, so a run can return fewer rows than `maxResults`. The Actor does not return lawyer email addresses unless `fetchDetails: true` and the profile publicly lists one. Card practice areas are limited to 8 and may miss areas visible only on the profile; `all_practice_areas` covers that when details are fetched.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.025 | $0.0225 | $0.02125 | $0.02 | $0.01875 | $0.0175 |

The Free plan price is $25.00 per 1,000 lawyers. The Store page lists "from $20.00 / 1,000 lawyers", which is the Gold plan rate; Platinum is $0.01875 and Diamond is $0.0175 per lawyer. The start event is charged once per GB of memory with a minimum of one event. The starter requests `memory=512`, so the start event is charged once. The Actor's live default run options list 4096 MB of memory and a 3600 second timeout; the starter overrides memory to 512 MB so a run does not charge four start events.

The starter sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + rows * $0.025` on the Free plan, where `rows` is `maxResults` (or 100 when `maxResults` is `0`). Default input caps at `$0.07505`; one lawyer caps at `$0.02505`; ten lawyers cap at `$0.25005`; 100 lawyers cap at `$2.50005`; 5000 lawyers cap at `$125.00005`. The cap is a ceiling, not a fixed charge: Apify charges only for the events the Actor actually records. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor searches anwalt.de by German city and practice area or exact search URLs, paginates results, parses lawyer cards and optionally visits profiles for extra public fields. It uses curl-cffi TLS impersonation, a homepage cookie warm-up and a German residential proxy configured by default, with no headless browser. It handles public anwalt.de pages only.

It does not log into anwalt.de, bypass a login wall, solve captchas, scrape private account areas, return full review texts, verify an email address or phone number, enrich from third-party registries, or guarantee complete coverage of every lawyer in a city. Card parsing is heuristic, so always spot-check a sample before a large outreach run. anwalt.de can change its markup, rate-limit residential IPs or block automated traffic at any time. Do not use the output for unsolicited marketing; check anwalt.de's terms, robots rules and applicable law before each use case.

## Data rights and responsible use

The Actor returns personal data such as names, firm names, addresses, phone numbers, email addresses and profile links. You are the controller of the data you collect: establish a lawful basis under the GDPR and similar laws, collect only the fields you need, keep a record of the run you used and honor objections and opt-outs. Do not use the rows for unsolicited marketing. The starter stores nothing itself beyond the files you ask it to write; the run dataset and logs stay in your Apify account under Apify's terms. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by Apify or anwalt.de.

## Who is this for?

Legal-tech and legal-marketing teams building city and practice-area lawyer lists; B2B sales teams researching firms that handle a specific area; CRM and dialer builders importing phone and address fields; market researchers comparing lawyer density, specialist share and ratings across German cities; and developers who want a working Apify run-sync example with a computed charge cap, CSV export and clean lead fields instead of writing an API client by hand.

## FAQ

### What does the Anwalt.de Scraper Actor return?

It returns one row per lawyer with `slug`, `url`, `title`, `name`, `is_specialist`, `law_firm`, `address`, `phone`, `practice_areas`, `rating`, `review_count`, `distance_km`, `last_review_excerpt`, `search_city`, `search_practice_area` and `scraped_at`. With `fetchDetails: true` it adds `email`, `website`, `bio`, `all_practice_areas` and `languages` when anwalt.de lists them. The starter adds lead and run-total fields on top. You call it with a free Apify API token; anwalt.de needs no account, login or API key from you.

### How do I scrape German lawyers by city and practice area?

Set `city` (for example `Berlin` or `Hamburg`) and `practiceArea` (the anwalt.de slug, for example `familienrecht`, `arbeitsrecht`, `strafrecht` or `mietrecht`), then run the Actor. The CLI defaults are `Berlin` and `familienrecht`; change them with `--city` and `--practice-area` or pass exact search pages with `--start-url`.

### How do I get only certified specialists (Fachanwälte)?

Set `specialistOnly: true` in the input or pass `--specialist-only` to either CLI. The Actor adds `fachanwalt=1` to the search URL, and every row also carries an `is_specialist` flag so you can filter mixed results.

### How do I get email addresses, websites and bios for lawyers?

Set `fetchDetails: true` or pass `--fetch-details`. The Actor visits each lawyer profile and adds `email`, `website`, `bio`, `all_practice_areas` and `languages` when those are publicly listed. This makes one extra request per lawyer and can be slower, so keep `maxResults` modest and raise `delaySeconds` if needed. In the live three-row sample with `fetchDetails: false`, no email or website fields were present.

### Why is `maxResults: 0` charged like 100 rows?

The input schema calls `0` unlimited, but build `1.0.10` reads `maxResults` as `int(actor_input.get("maxResults") or 100)`, so `0` falls back to 100 rows. The starter keeps `0` in the request for schema compatibility and computes the worst-case cap for 100 rows, `$2.50005`. Use an explicit `maxResults` from 1 to 5000 to size the cap exactly.

### How much does a run cost?

On the Apify Free plan, $0.00005 for the Actor Start event plus $0.025 per saved lawyer ($25.00 per 1,000 lawyers). With `memory=512` at most one start event is charged. Default input (3 lawyers) caps at `$0.07505`; one lawyer caps at `$0.02505`; ten lawyers cap at `$0.25005`; 100 lawyers cap at `$2.50005`. The Store page shows "from $20.00 / 1,000 lawyers" on the Gold plan. Apify charges only for events actually recorded, and `--dry-run` previews the request and cap before any run.

### Does the Actor need a browser or an anwalt.de login?

No. It uses curl-cffi Chrome TLS impersonation, a homepage warm-up for cookies and a German residential proxy, with no headless browser, no anwalt.de account and no target-site cookie handling. That keeps runs light, but it also means a markup change or a residential IP block can lower the row count.

### Can I export lawyer rows to CSV?

Yes. Add `--csv lawyers.csv` to either CLI. The CSV columns are the 21 Actor fields (`slug` through `languages`) followed by the 30 starter fields (`profile_key` through `top_practice_area`), with booleans as `true` or `false`, nulls as empty cells and lists joined with `; `.

### Can I use exact anwalt.de search URLs?

Yes. Pass `--start-url "https://www.anwalt.de/anwaelte?ort=Berlin&rechtsgebiet=familienrecht"` once or several times. The starter sends `startUrls` and omits `city` and `practiceArea`, matching the Actor's rule that `startUrls` overrides the generated search URL.

### Is scraping anwalt.de legal, and can I use the data for outreach?

The Actor extracts publicly listed lawyer profile data. You are responsible for your use: establish a GDPR lawful basis, collect only the fields you need, respect anwalt.de's terms and robots rules and applicable law, and do not send unsolicited marketing or ignore opt-outs. Full user reviews are not republished, only a short `last_review_excerpt` when parsed.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify Task with your `city`, `practiceArea` and `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors. Keep each run's dataset ID and run ID if you need a historical trail.

### Is this an official product of Apify or anwalt.de?

No. This is an independent MIT-licensed starter and an independent Apify Actor published by benthepythondev. It is not affiliated with or endorsed by Apify or anwalt.de.

## Attribution and links

- Apify Actor: [Anwalt.de Scraper - German Lawyer Leads & Contacts](https://apify.com/benthepythondev/anwalt-de-scraper)
- Actor markdown twin: [anwalt-de-scraper.md](https://apify.com/benthepythondev/anwalt-de-scraper.md)
- Actor OpenAPI definition: [anwalt-de-scraper/api/openapi](https://apify.com/benthepythondev/anwalt-de-scraper/api/openapi)
- Apify API token and integrations: [Apify Console - API and Integrations](https://console.apify.com/settings/integrations)
- Apify run-sync-get-dataset-items API: [Apify API v2 docs](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- Apify pay-per-event pricing: [Apify pay-per-event docs](https://docs.apify.com/actors/monetize/pay-per-event)
- Other Apify Actors by benthepythondev: [benthepythondev](https://apify.com/benthepythondev)
- Related same-publisher Actors: [Jameda Scraper](https://apify.com/benthepythondev/jameda-scraper), [Business Contact Scraper](https://apify.com/benthepythondev/business-contact-scraper), [Gelbe Seiten Scraper](https://apify.com/benthepythondev/gelbe-seiten-scraper), [Smart Email Finder & Verifier](https://apify.com/benthepythondev/smart-email-finder-verifier)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
