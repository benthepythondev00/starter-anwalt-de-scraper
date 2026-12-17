#!/usr/bin/env node
// Zero-dependency CLI starter for the Anwalt.de Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/anwalt_cli.mjs
//   node node/anwalt_cli.mjs --city Hamburg --practice-area arbeitsrecht --max-results 10
//   node node/anwalt_cli.mjs --city Berlin --fetch-details --specialist-only
//   node node/anwalt_cli.mjs --start-url "https://www.anwalt.de/anwaelte?ort=Berlin" --max-results 5
//   node node/anwalt_cli.mjs --output lawyers.json --csv lawyers.csv
//   node node/anwalt_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~anwalt-de-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/anwalt-de-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_CITY = "Berlin";
const DEFAULT_PRACTICE_AREA = "familienrecht";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 5000;
const ZERO_FALLBACK_ROWS = 100;
const DEFAULT_DELAY_SECONDS = 1.5;
const MIN_DELAY_SECONDS = 0.5;
const MAX_DELAY_SECONDS = 10.0;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 256;
const MAX_MEMORY_MB = 4096;
const START_EVENT_USD = 0.00005;
const LAWYER_EVENT_USD = 0.025;
const DEFAULT_PROXY_CONFIGURATION = {
  useApifyProxy: true,
  apifyProxyGroups: ["RESIDENTIAL"],
  apifyProxyCountry: "DE",
};

const ACTOR_FIELDS = [
  "slug",
  "url",
  "title",
  "name",
  "is_specialist",
  "law_firm",
  "address",
  "phone",
  "practice_areas",
  "rating",
  "review_count",
  "distance_km",
  "last_review_excerpt",
  "search_city",
  "search_practice_area",
  "scraped_at",
  "email",
  "website",
  "bio",
  "all_practice_areas",
  "languages",
];

const DERIVED_FIELDS = [
  "profile_key",
  "primary_practice_area",
  "practice_area_count",
  "has_phone",
  "has_address",
  "has_email",
  "has_website",
  "phone_digits",
  "email_domain",
  "website_host",
  "postal_code",
  "rating_band",
  "search_city_key",
  "search_practice_area_key",
  "has_details",
  "records_returned",
  "unique_profiles",
  "specialist_count",
  "with_phone_count",
  "with_address_count",
  "with_email_count",
  "with_website_count",
  "with_rating_count",
  "with_details_count",
  "avg_rating",
  "total_reviews",
  "unique_firms",
  "unique_search_cities",
  "practice_area_rows",
  "top_practice_area",
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];
const POSTAL_CODE_PATTERN = /(?<![0-9])([0-9]{5})(?![0-9])/;

function cleanText(value = null) {
  if (value === null || value === undefined) return "";
  return String(value).trim().split(/\s+/).filter(Boolean).join(" ");
}

function cleanList(value = null) {
  if (value === null || value === undefined) return [];
  if (typeof value === "string") {
    const text = value.trim();
    return text ? [text] : [];
  }
  if (!Array.isArray(value)) return [];
  const out = [];
  for (const item of value) {
    if (item === null || item === undefined) continue;
    const text = String(item).trim();
    if (text && !out.includes(text)) out.push(text);
  }
  return out;
}

function cleanStartUrls(urls = null) {
  if (urls === null || urls === undefined) return [];
  const items = Array.isArray(urls) ? urls : [urls];
  const out = [];
  for (const item of items) {
    if (item === null || item === undefined) continue;
    const raw = String(item).trim();
    if (raw && !out.includes(raw)) out.push(raw);
  }
  return out;
}

function parseIntStrict(value, fallback) {
  if (typeof value === "boolean") return fallback;
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function parseFloatStrict(value, fallback) {
  if (typeof value === "boolean") return fallback;
  if (typeof value === "number") return Number.isFinite(value) ? value : fallback;
  if (typeof value === "string" && value.trim() !== "") {
    const number = Number(value.trim());
    return Number.isFinite(number) ? number : fallback;
  }
  return fallback;
}

function cloneProxyConfiguration() {
  return {
    useApifyProxy: DEFAULT_PROXY_CONFIGURATION.useApifyProxy,
    apifyProxyGroups: [...DEFAULT_PROXY_CONFIGURATION.apifyProxyGroups],
    apifyProxyCountry: DEFAULT_PROXY_CONFIGURATION.apifyProxyCountry,
  };
}

function buildInput(
  city = DEFAULT_CITY,
  practiceArea = DEFAULT_PRACTICE_AREA,
  specialistOnly = false,
  startUrls = null,
  fetchDetails = false,
  maxResults = DEFAULT_MAX_RESULTS,
  delaySeconds = DEFAULT_DELAY_SECONDS,
) {
  const payload = {};
  const urls = cleanStartUrls(startUrls);
  if (urls.length) {
    payload.startUrls = urls;
  } else {
    const cityText = cleanText(city);
    const areaText = cleanText(practiceArea).toLowerCase();
    if (cityText) payload.city = cityText;
    if (areaText) payload.practiceArea = areaText;
  }
  payload.specialistOnly = Boolean(specialistOnly);
  payload.fetchDetails = Boolean(fetchDetails);
  let maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  if (maxInt !== 0) {
    maxInt = Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt));
  }
  payload.maxResults = maxInt;
  let delay = parseFloatStrict(delaySeconds, DEFAULT_DELAY_SECONDS);
  delay = Math.max(MIN_DELAY_SECONDS, Math.min(MAX_DELAY_SECONDS, delay));
  payload.delaySeconds = delay;
  payload.proxyConfiguration = cloneProxyConfiguration();
  return payload;
}

function effectiveMaxResults(actorInput) {
  const raw = parseIntStrict(actorInput.maxResults, DEFAULT_MAX_RESULTS);
  if (raw === 0) return ZERO_FALLBACK_ROWS;
  return Math.max(1, Math.min(MAX_RESULTS_LIMIT, raw));
}

function maxRows(actorInput) {
  return effectiveMaxResults(actorInput);
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * LAWYER_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function absolute(value) {
  const text = value === null || value === undefined ? "" : String(value).trim();
  if (text && !/^[a-z][a-z0-9+.-]*:\/\//i.test(text)) {
    return `https://${text}`;
  }
  return text;
}

function parsedUrl(value) {
  const text = absolute(value);
  if (!text || /\s/.test(text)) return null;
  let parsed;
  try {
    parsed = new URL(text);
  } catch {
    return null;
  }
  if (!["http:", "https:"].includes(parsed.protocol)) return null;
  return parsed;
}

function host(value) {
  const parsed = parsedUrl(value);
  if (!parsed) return null;
  const name = (parsed.hostname || "").toLowerCase();
  return name || null;
}

function emailDomain(value) {
  const text = cleanText(value).toLowerCase();
  if (!text || /\s/.test(text) || !text.includes("@")) return null;
  const at = text.lastIndexOf("@");
  const domain = text.slice(at + 1);
  return text.slice(0, at) && domain ? domain : null;
}

function phoneDigits(value) {
  const text = cleanText(value);
  if (!text) return null;
  const digits = text.replace(/[^0-9]/g, "");
  return digits || null;
}

function postalCode(value) {
  const text = cleanText(value);
  if (!text) return null;
  const match = text.match(POSTAL_CODE_PATTERN);
  return match ? match[1] : null;
}

function ratingBand(value) {
  const number = parseFloatStrict(value, Number.NaN);
  if (!Number.isFinite(number)) return null;
  if (number >= 4.5) return "high";
  if (number >= 3.5) return "mid";
  return "low";
}

function profileKey(row) {
  const slug = cleanText(row.slug).toLowerCase();
  if (slug) return slug;
  const parsed = parsedUrl(row.url);
  if (!parsed) return null;
  const parts = (parsed.pathname || "").split("/").filter(Boolean);
  if (!parts.length) return null;
  let last = parts[parts.length - 1];
  try {
    last = decodeURIComponent(last);
  } catch {
    last = parts[parts.length - 1];
  }
  return last.toLowerCase() || null;
}

function practiceAreasList(row) {
  return cleanList(row.practice_areas);
}

function rowFields(row) {
  const areas = practiceAreasList(row);
  const hasEmail = Boolean(cleanText(row.email));
  const hasWebsite = Boolean(cleanText(row.website));
  const hasDetails = Boolean(
    hasEmail ||
      hasWebsite ||
      cleanText(row.bio) ||
      cleanList(row.all_practice_areas).length ||
      cleanList(row.languages).length,
  );
  return {
    profile_key: profileKey(row),
    primary_practice_area: areas.length ? areas[0] : null,
    practice_area_count: areas.length,
    has_phone: Boolean(cleanText(row.phone)),
    has_address: Boolean(cleanText(row.address)),
    has_email: hasEmail,
    has_website: hasWebsite,
    phone_digits: phoneDigits(row.phone),
    email_domain: emailDomain(row.email),
    website_host: host(row.website),
    postal_code: postalCode(row.address),
    rating_band: ratingBand(row.rating),
    search_city_key: cleanText(row.search_city).toLowerCase() || null,
    search_practice_area_key: cleanText(row.search_practice_area).toLowerCase() || null,
    has_details: hasDetails,
  };
}

function cleanString(value) {
  return value === null || value === undefined ? "" : String(value).trim();
}

function roundHalfUp2(value) {
  return Math.floor(value * 100 + 0.5) / 100;
}

function runStats(rows) {
  const keys = new Set(rows.map((row) => row.profile_key).filter(Boolean));
  const firms = new Set(
    rows.map((row) => cleanString(row.law_firm)).filter(Boolean),
  );
  const cities = new Set(
    rows
      .map((row) => row.search_city_key)
      .filter((value) => typeof value === "string" && value),
  );
  const ratings = [];
  for (const row of rows) {
    const number = parseFloatStrict(row.rating, Number.NaN);
    if (Number.isFinite(number)) ratings.push(number);
  }
  const avgRating = ratings.length
    ? roundHalfUp2(ratings.reduce((sum, value) => sum + value, 0) / ratings.length)
    : null;
  let totalReviews = 0;
  for (const row of rows) {
    totalReviews += Math.max(0, parseIntStrict(row.review_count, 0));
  }
  const areaCounts = new Map();
  for (const row of rows) {
    for (const area of practiceAreasList(row)) {
      areaCounts.set(area, (areaCounts.get(area) || 0) + 1);
    }
  }
  let topPracticeArea = null;
  if (areaCounts.size) {
    const sorted = [...areaCounts.entries()].sort((a, b) => {
      if (b[1] !== a[1]) return b[1] - a[1];
      const lowerA = a[0].toLowerCase();
      const lowerB = b[0].toLowerCase();
      if (lowerA < lowerB) return -1;
      if (lowerA > lowerB) return 1;
      if (a[0] < b[0]) return -1;
      if (a[0] > b[0]) return 1;
      return 0;
    });
    topPracticeArea = sorted[0][0];
  }
  return {
    records_returned: rows.length,
    unique_profiles: keys.size,
    specialist_count: rows.filter((row) => row.is_specialist === true).length,
    with_phone_count: rows.filter((row) => row.has_phone === true).length,
    with_address_count: rows.filter((row) => row.has_address === true).length,
    with_email_count: rows.filter((row) => row.has_email === true).length,
    with_website_count: rows.filter((row) => row.has_website === true).length,
    with_rating_count: ratings.length,
    with_details_count: rows.filter((row) => row.has_details === true).length,
    avg_rating: avgRating,
    total_reviews: totalReviews,
    unique_firms: firms.size,
    unique_search_cities: cities.size,
    practice_area_rows: rows.filter(
      (row) => parseIntStrict(row.practice_area_count, 0) > 0,
    ).length,
    top_practice_area: topPracticeArea,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    if (row.status === "no_results" && !row.slug && !row.url && !row.name) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    if (value.some((item) => item !== null && typeof item === "object")) {
      return JSON.stringify(value);
    }
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 lawyer records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} lawyer record(s), ` +
    `${stats.with_phone_count} with phone, ` +
    `${stats.with_address_count} with address, ` +
    `${stats.with_email_count} with email`
  );
}

function parseArgs(argv) {
  const args = {
    city: DEFAULT_CITY,
    practiceArea: DEFAULT_PRACTICE_AREA,
    specialistOnly: false,
    startUrls: [],
    fetchDetails: false,
    maxResults: DEFAULT_MAX_RESULTS,
    delaySeconds: DEFAULT_DELAY_SECONDS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--city", "city"],
    ["--practice-area", "practiceArea"],
    ["--start-url", "startUrls"],
    ["--max-results", "maxResults"],
    ["--delay-seconds", "delaySeconds"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--specialist-only") {
      args.specialistOnly = true;
      continue;
    }
    if (item === "--fetch-details") {
      args.fetchDetails = true;
      continue;
    }
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (["delaySeconds", "maxCharge"].includes(key)) {
      if (raw.trim() === "") fail(`${item} requires a number`);
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else if (key === "startUrls") {
      args.startUrls.push(raw);
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Scrape German lawyer profiles from anwalt.de with the Anwalt.de Scraper Apify Actor.",
      "",
      "Options:",
      `  --city NAME             German city to search lawyers in (default ${DEFAULT_CITY})`,
      `  --practice-area SLUG    Practice area slug, e.g. familienrecht or arbeitsrecht (default ${DEFAULT_PRACTICE_AREA})`,
      "  --specialist-only       Only include certified Fachanwaelte",
      "  --start-url URL         Direct anwalt.de search URL; repeatable. Overrides city and practice area.",
      "  --fetch-details         Visit each profile for email, website, bio, all practice areas and languages",
      `  --max-results N         Maximum lawyers to scrape, 1-${MAX_RESULTS_LIMIT}; 0 acts like ${ZERO_FALLBACK_ROWS} rows in build 1.0.10 (default ${DEFAULT_MAX_RESULTS})`,
      `  --delay-seconds N       Polite delay between requests, ${MIN_DELAY_SECONDS}-${MAX_DELAY_SECONDS} seconds (default ${DEFAULT_DELAY_SECONDS})`,
      "  --max-charge USD        Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS          Apify run timeout in seconds",
      `  --memory MB             Apify run memory in MB, ${MIN_MEMORY_MB}-${MAX_MEMORY_MB} (default ${DEFAULT_MEMORY_MB})`,
      "  --token TOKEN           Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE           Write the full JSON rows to this file",
      "  --csv FILE              Write a flat CSV to this file",
      "  --dry-run               Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-anwalt-de-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
      signal: AbortSignal.timeout(900000),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  const payload = buildInput(
    args.city,
    args.practiceArea,
    args.specialistOnly,
    args.startUrls,
    args.fetchDetails,
    args.maxResults,
    args.delaySeconds,
  );
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: maxRows(payload),
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
