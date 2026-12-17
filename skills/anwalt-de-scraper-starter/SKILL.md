---
name: anwalt-de-scraper-starter
description: Scrape German lawyer profiles from anwalt.de with the Anwalt.de Scraper Apify Actor. Returns JSON rows with slug, url, title, name, is_specialist, law_firm, address, phone, practice_areas, rating, review_count, distance_km, last_review_excerpt, search_city, search_practice_area, scraped_at and optional email, website, bio, all_practice_areas, languages plus derived profile_key, primary_practice_area, practice_area_count, has_phone, has_address, has_email, has_website, phone_digits, email_domain, website_host, postal_code, rating_band, has_details and run totals. Use for German lawyer lead lists, Fachanwalt filtering, legal market research, CSV exports and agent workflows in Python or Node.js. Needs only a free Apify token.
---

# Anwalt.de Scraper Starter

## What this skill does

This skill runs the public [Anwalt.de Scraper Apify Actor](https://apify.com/benthepythondev/anwalt-de-scraper) and returns structured German lawyer profile rows with `slug`, `url`, `title`, `name`, `is_specialist`, `law_firm`, `address`, `phone`, `practice_areas`, `rating`, `review_count`, `distance_km`, `last_review_excerpt`, `search_city`, `search_practice_area` and `scraped_at`, plus optional `email`, `website`, `bio`, `all_practice_areas` and `languages` when `fetchDetails` is true. The starter adds `profile_key`, `primary_practice_area`, `practice_area_count`, `has_phone`, `has_address`, `has_email`, `has_website`, `phone_digits`, `email_domain`, `website_host`, `postal_code`, `rating_band`, `search_city_key`, `search_practice_area_key`, `has_details`, `records_returned`, `unique_profiles`, `specialist_count`, `with_phone_count`, `with_address_count`, `with_email_count`, `with_website_count`, `with_rating_count`, `with_details_count`, `avg_rating`, `total_reviews`, `unique_firms`, `unique_search_cities`, `practice_area_rows` and `top_practice_area`. Only a free Apify token is needed; anwalt.de needs no API key.

Use it when a task asks to scrape anwalt.de, build a list of German lawyers or law firms by city and practice area, keep only certified Fachanwälte, get lawyer phone numbers and addresses, enrich profiles with public emails, websites and bios, compare rating and review counts across cities, or export legal lead rows to CSV. The Actor searches by `city` and `practiceArea` slug or exact `startUrls`, paginates results, parses each lawyer card, and optionally visits profiles for detail fields. It uses curl-cffi Chrome TLS impersonation and a German residential proxy by default, with no browser or anwalt.de login.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/anwalt_cli.py --city Berlin --practice-area familienrecht --max-results 3 --output lawyers.json --csv lawyers.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~anwalt-de-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.07505&memory=512&timeout=600" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"city":"Berlin","practiceArea":"familienrecht","specialistOnly":false,"fetchDetails":false,"maxResults":3,"delaySeconds":1.5,"proxyConfiguration":{"useApifyProxy":true,"apifyProxyGroups":["RESIDENTIAL"],"apifyProxyCountry":"DE"}}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/anwalt_cli.mjs --city Hamburg --practice-area arbeitsrecht --max-results 10 --output lawyers.json --csv lawyers.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `city` | string | German city to search, for example `Berlin`, `München` or `Hamburg`. Leave empty for nationwide. Default and prefill: `Berlin`. |
| `practiceArea` | string | anwalt.de practice area slug, for example `familienrecht`, `arbeitsrecht`, `strafrecht` or `mietrecht`. Leave empty for all areas. Default and prefill: `familienrecht`. |
| `specialistOnly` | boolean | Keep only certified Fachanwälte. Default false. |
| `startUrls` | array of strings | Direct anwalt.de search URLs. Overrides `city` and `practiceArea`. |
| `fetchDetails` | boolean | Visit each profile for `email`, `website`, `bio`, `all_practice_areas` and `languages`. Default false. |
| `maxResults` | integer | Maximum lawyers to scrape, 0 to 5000 with default and prefill 3. Build 1.0.10 treats `0` as 100 rows. |
| `delaySeconds` | number | Polite delay between requests, 0.5 to 10 seconds. Default 1.5. |
| `proxyConfiguration` | object | Apify proxy settings. The schema default is Apify residential proxy in country `DE`; the starter sends it on every run. |

The CLI also accepts `--city`, `--practice-area`, `--specialist-only`, repeatable `--start-url`, `--fetch-details`, `--max-results`, `--delay-seconds`, `--max-charge`, `--timeout`, `--memory` (256 to 4096), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `slug` | anwalt.de profile slug. |
| `url` | Full profile URL. |
| `title` | `Rechtsanwalt` or `Fachanwalt`. |
| `name` | Lawyer or firm name derived from the slug. |
| `is_specialist` | True when the card carries the specialist title. |
| `law_firm` | Firm or Kanzlei name when parsed. |
| `address` | Street and postal city when parsed, else null. |
| `phone` | First plausible phone number on the card. |
| `practice_areas` | Up to 8 practice areas from the card. |
| `rating` | Decimal rating when shown, else null. |
| `review_count` | Review count when shown, else null. |
| `distance_km` | Distance from the searched city when shown. |
| `last_review_excerpt` | Latest review sentence when parsed; full reviews are not republished. |
| `search_city` | City from the input, else null with `startUrls`. |
| `search_practice_area` | Practice area from the input, else null with `startUrls`. |
| `scraped_at` | ISO 8601 UTC timestamp. |
| `email` | Profile email when `fetchDetails: true` and a `mailto:` link exists. |
| `website` | External website when `fetchDetails: true` and linked. |
| `bio` | Profile description up to 4000 characters when `fetchDetails: true`. |
| `all_practice_areas` | Full practice-area list when `fetchDetails: true`. |
| `languages` | Profile languages when `fetchDetails: true`. |
| `profile_key` | Lowercase slug, or last URL path segment when slug is missing. |
| `primary_practice_area` | First non-empty practice area, or null. |
| `practice_area_count` | Number of non-empty practice areas. |
| `has_phone` | True when phone is non-empty. |
| `has_address` | True when address is non-empty. |
| `has_email` | True when email is non-empty. |
| `has_website` | True when website is non-empty. |
| `phone_digits` | Digits only from phone, or null. |
| `email_domain` | Lowercase email domain, or null. |
| `website_host` | Lowercase website hostname, or null. |
| `postal_code` | First 5-digit German postal code in address, or null. |
| `rating_band` | `high` at 4.5 or more, `mid` at 3.5 to 4.49, `low` below 3.5, null when unrated. |
| `search_city_key` | Lowercase search city, or null. |
| `search_practice_area_key` | Lowercase search practice area, or null. |
| `has_details` | True when any detail field has a value. |
| `records_returned` | Rows in the run after sentinel filtering. |
| `unique_profiles` | Distinct non-empty profile keys. |
| `specialist_count` | Rows where `is_specialist` is true. |
| `with_phone_count` | Rows with a phone. |
| `with_address_count` | Rows with an address. |
| `with_email_count` | Rows with an email. |
| `with_website_count` | Rows with a website. |
| `with_rating_count` | Rows with a numeric rating. |
| `with_details_count` | Rows where `has_details` is true. |
| `avg_rating` | Mean numeric rating rounded half up to 2 decimals, or null. |
| `total_reviews` | Sum of non-negative review counts. |
| `unique_firms` | Distinct non-empty firm names. |
| `unique_search_cities` | Distinct non-empty search city keys. |
| `practice_area_rows` | Rows with at least one practice area. |
| `top_practice_area` | Most frequent practice area, ties alphabetical, or null. |

## Cost rule

The Free Apify plan charges $0.025 per lawyer ($25.00 per 1,000 lawyers) plus a $0.00005 Actor Start event per GB of memory with a minimum of one event. Bronze pays $0.0225 per lawyer and $0.000045 per start event, Silver $0.02125 and $0.0000425, Gold $0.02 ($20.00 per 1,000 lawyers from the Store page) and $0.00004, Platinum $0.01875 and $0.0000375, Diamond $0.0175 and $0.000035. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + rows * $0.025`, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default input caps at `$0.07505`; one lawyer caps at `$0.02505`; ten lawyers cap at `$0.25005`; 100 lawyers cap at `$2.50005`; 5000 lawyers cap at `$125.00005`. The Actor's live default run options list 4096 MB and 3600 seconds, which would charge four start events; the starter's memory override avoids that.

## Limits and data quirks

Build `1.0.10` reads `maxResults` as `int(actor_input.get("maxResults") or 100)`, so `0` behaves like 100 rows instead of unlimited; the starter keeps `0` in the payload and computes the cap for 100 rows. Card parsing is heuristic: optional fields such as `address`, `law_firm`, `rating` and `last_review_excerpt` can be null on individual rows. In the live three-row sample, Karina Tischler had no address, Isabel Fritsch had no firm, and two rows had no review excerpt. `fetchDetails: true` adds one profile request per lawyer and only returns fields anwalt.de publicly lists; without it, `email`, `website`, `bio`, `all_practice_areas` and `languages` are absent. Card `practice_areas` stops at 8, while `all_practice_areas` carries the full profile list when details are fetched. A block or failed fetch rotates the residential session once and can return fewer rows than `maxResults`. The Actor does not solve captchas, log into anwalt.de, return full review texts or guarantee complete city coverage.

## Data rights

The output includes personal data such as names, addresses, phone numbers and email addresses. Establish a lawful basis under the GDPR and similar laws, collect only the fields you need, keep the run ID and dataset ID with reused rows, and honor objections and opt-outs. Do not use the rows for unsolicited marketing. The starter stores nothing beyond the files you ask it to write. This is an independent MIT-licensed starter, not an official Apify or anwalt.de product.

## Files

- `python/anwalt_cli.py` and `node/anwalt_cli.mjs`: zero-dependency CLIs with `--city`, `--practice-area`, `--specialist-only`, `--start-url`, `--fetch-details`, `--max-results`, `--delay-seconds`, `--max-charge`, `--timeout`, `--memory`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `pZgcwNRNrLzt8KzGB`
- `docs/starter-research.md`: live pricing, adjacent listings, source behavior and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
