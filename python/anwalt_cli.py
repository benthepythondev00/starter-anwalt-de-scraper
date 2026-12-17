#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Anwalt.de Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/anwalt_cli.py
    python3 python/anwalt_cli.py --city Hamburg --practice-area arbeitsrecht --max-results 10
    python3 python/anwalt_cli.py --city Berlin --fetch-details --specialist-only
    python3 python/anwalt_cli.py --start-url "https://www.anwalt.de/anwaelte?ort=Berlin" --max-results 5
    python3 python/anwalt_cli.py --output lawyers.json --csv lawyers.csv
    python3 python/anwalt_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~anwalt-de-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/anwalt-de-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_CITY = "Berlin"
DEFAULT_PRACTICE_AREA = "familienrecht"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 5000
ZERO_FALLBACK_ROWS = 100
DEFAULT_DELAY_SECONDS = 1.5
MIN_DELAY_SECONDS = 0.5
MAX_DELAY_SECONDS = 10.0
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 256
MAX_MEMORY_MB = 4096
START_EVENT_USD = 0.00005
LAWYER_EVENT_USD = 0.025
DEFAULT_PROXY_CONFIGURATION = {
    "useApifyProxy": True,
    "apifyProxyGroups": ["RESIDENTIAL"],
    "apifyProxyCountry": "DE",
}

ACTOR_FIELDS = [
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
]

DERIVED_FIELDS = [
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
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS

POSTAL_CODE_PATTERN = re.compile(r"(?<![0-9])([0-9]{5})(?![0-9])")


def clean_text(value: Any = None) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def clean_list(value: Any = None) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value:
        if item is None:
            continue
        text = str(item).strip()
        if text and text not in out:
            out.append(text)
    return out


def clean_start_urls(urls: Any = None) -> List[str]:
    if urls is None:
        return []
    items = urls if isinstance(urls, (list, tuple)) else [urls]
    out: List[str] = []
    for item in items:
        if item is None:
            continue
        raw = str(item).strip()
        if raw and raw not in out:
            out.append(raw)
    return out


def parse_int_strict(value: Any, fallback: int) -> int:
    if isinstance(value, bool):
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    return fallback


def parse_float_strict(value: Any, fallback: float) -> float:
    if isinstance(value, bool):
        return fallback
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else fallback
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return fallback
        return number if math.isfinite(number) else fallback
    return fallback


def build_input(
    city: Any = DEFAULT_CITY,
    practice_area: Any = DEFAULT_PRACTICE_AREA,
    specialist_only: bool = False,
    start_urls: Any = None,
    fetch_details: bool = False,
    max_results: Any = DEFAULT_MAX_RESULTS,
    delay_seconds: Any = DEFAULT_DELAY_SECONDS,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    payload: Dict[str, Any] = {}
    urls = clean_start_urls(start_urls)
    if urls:
        payload["startUrls"] = urls
    else:
        city_text = clean_text(city)
        area_text = clean_text(practice_area).lower()
        if city_text:
            payload["city"] = city_text
        if area_text:
            payload["practiceArea"] = area_text
    payload["specialistOnly"] = bool(specialist_only)
    payload["fetchDetails"] = bool(fetch_details)
    max_int = parse_int_strict(max_results, DEFAULT_MAX_RESULTS)
    if max_int != 0:
        max_int = max(1, min(MAX_RESULTS_LIMIT, max_int))
    payload["maxResults"] = max_int
    delay = parse_float_strict(delay_seconds, DEFAULT_DELAY_SECONDS)
    delay = max(MIN_DELAY_SECONDS, min(MAX_DELAY_SECONDS, delay))
    payload["delaySeconds"] = delay
    payload["proxyConfiguration"] = dict(DEFAULT_PROXY_CONFIGURATION)
    return payload


def effective_max_results(actor_input: Dict[str, Any]) -> int:
    """Worst-case row count for the current build.

    Build 1.0.10 reads maxResults as int(actor_input.get("maxResults") or 100),
    so a schema value of 0 acts like 100 rows rather than an unlimited run.
    """
    raw = parse_int_strict(actor_input.get("maxResults"), DEFAULT_MAX_RESULTS)
    if raw == 0:
        return ZERO_FALLBACK_ROWS
    return max(1, min(MAX_RESULTS_LIMIT, raw))


def max_rows(actor_input: Dict[str, Any]) -> int:
    return effective_max_results(actor_input)


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus at most maxResults lawyer rows."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * LAWYER_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _absolute(value: Any) -> str:
    text = str(value).strip() if value is not None else ""
    if text and not re.match(r"^[a-z][a-z0-9+.-]*://", text, re.IGNORECASE):
        return "https://" + text
    return text


def _parsed(value: Any):
    text = _absolute(value)
    if not text or any(ch.isspace() for ch in text):
        return None
    try:
        parsed = urlparse(text)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return None
        parsed.port  # raises ValueError on a malformed port, matching the URL parser in Node
    except ValueError:
        return None
    return parsed


def host(value: Any) -> Optional[str]:
    parsed = _parsed(value)
    if parsed is None:
        return None
    name = (parsed.hostname or "").lower()
    return name or None


def email_domain(value: Any) -> Optional[str]:
    text = clean_text(value).lower()
    if not text or any(ch.isspace() for ch in text) or "@" not in text:
        return None
    local, domain = text.rsplit("@", 1)
    return domain if local and domain else None


def phone_digits(value: Any) -> Optional[str]:
    text = clean_text(value)
    if not text:
        return None
    digits = re.sub(r"[^0-9]", "", text)
    return digits or None


def postal_code(value: Any) -> Optional[str]:
    text = clean_text(value)
    if not text:
        return None
    match = POSTAL_CODE_PATTERN.search(text)
    return match.group(1) if match else None


def rating_band(value: Any) -> Optional[str]:
    number = parse_float_strict(value, float("nan"))
    if not math.isfinite(number):
        return None
    if number >= 4.5:
        return "high"
    if number >= 3.5:
        return "mid"
    return "low"


def profile_key(row: Dict[str, Any]) -> Optional[str]:
    slug = clean_text(row.get("slug")).lower()
    if slug:
        return slug
    parsed = _parsed(row.get("url"))
    if parsed is None:
        return None
    parts = [part for part in (parsed.path or "").split("/") if part]
    if not parts:
        return None
    return unquote(parts[-1]).lower() or None


def practice_areas_list(row: Dict[str, Any]) -> List[str]:
    return clean_list(row.get("practice_areas"))


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    areas = practice_areas_list(row)
    has_email = bool(clean_text(row.get("email")))
    has_website = bool(clean_text(row.get("website")))
    has_details = bool(
        has_email
        or has_website
        or clean_text(row.get("bio"))
        or clean_list(row.get("all_practice_areas"))
        or clean_list(row.get("languages"))
    )
    return {
        "profile_key": profile_key(row),
        "primary_practice_area": areas[0] if areas else None,
        "practice_area_count": len(areas),
        "has_phone": bool(clean_text(row.get("phone"))),
        "has_address": bool(clean_text(row.get("address"))),
        "has_email": has_email,
        "has_website": has_website,
        "phone_digits": phone_digits(row.get("phone")),
        "email_domain": email_domain(row.get("email")),
        "website_host": host(row.get("website")),
        "postal_code": postal_code(row.get("address")),
        "rating_band": rating_band(row.get("rating")),
        "search_city_key": clean_text(row.get("search_city")).lower() or None,
        "search_practice_area_key": clean_text(row.get("search_practice_area")).lower() or None,
        "has_details": has_details,
    }


def _clean_string(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def round_half_up_2(value: float) -> float:
    return math.floor(value * 100 + 0.5) / 100


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    keys = {row.get("profile_key") for row in rows if row.get("profile_key")}
    firms = {
        _clean_string(row.get("law_firm"))
        for row in rows
        if _clean_string(row.get("law_firm"))
    }
    cities = {
        row.get("search_city_key")
        for row in rows
        if isinstance(row.get("search_city_key"), str) and row.get("search_city_key")
    }
    ratings: List[float] = []
    for row in rows:
        number = parse_float_strict(row.get("rating"), float("nan"))
        if math.isfinite(number):
            ratings.append(number)
    avg_rating = round_half_up_2(sum(ratings) / len(ratings)) if ratings else None
    total_reviews = sum(
        max(0, parse_int_strict(row.get("review_count"), 0)) for row in rows
    )
    area_counts: Dict[str, int] = {}
    for row in rows:
        for area in practice_areas_list(row):
            area_counts[area] = area_counts.get(area, 0) + 1
    top_practice_area = None
    if area_counts:
        top_practice_area = sorted(
            area_counts.items(), key=lambda pair: (-pair[1], pair[0].lower(), pair[0])
        )[0][0]
    return {
        "records_returned": len(rows),
        "unique_profiles": len(keys),
        "specialist_count": sum(1 for row in rows if row.get("is_specialist") is True),
        "with_phone_count": sum(1 for row in rows if row.get("has_phone") is True),
        "with_address_count": sum(1 for row in rows if row.get("has_address") is True),
        "with_email_count": sum(1 for row in rows if row.get("has_email") is True),
        "with_website_count": sum(1 for row in rows if row.get("has_website") is True),
        "with_rating_count": len(ratings),
        "with_details_count": sum(1 for row in rows if row.get("has_details") is True),
        "avg_rating": avg_rating,
        "total_reviews": total_reviews,
        "unique_firms": len(firms),
        "unique_search_cities": len(cities),
        "practice_area_rows": sum(
            1 for row in rows if parse_int_strict(row.get("practice_area_count"), 0) > 0
        ),
        "top_practice_area": top_practice_area,
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field, drop the no_results sentinel, and add derived fields plus run totals."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if (
            row.get("status") == "no_results"
            and not row.get("slug")
            and not row.get("url")
            and not row.get("name")
        ):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        if any(isinstance(item, (dict, list, tuple)) for item in value):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-anwalt-de-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            body_text = response.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    try:
        payload = json.loads(body_text)
    except ValueError as exc:
        raise RuntimeError(f"Unexpected response from the Apify API: {body_text[:500]}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 lawyer records returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} lawyer record(s), "
        f"{stats['with_phone_count']} with phone, "
        f"{stats['with_address_count']} with address, "
        f"{stats['with_email_count']} with email"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape German lawyer profiles from anwalt.de with the Anwalt.de Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--city",
        default=DEFAULT_CITY,
        help=f"German city to search lawyers in, e.g. Berlin or Hamburg (default {DEFAULT_CITY})",
    )
    parser.add_argument(
        "--practice-area",
        default=DEFAULT_PRACTICE_AREA,
        help=(
            "Practice area slug as used on anwalt.de, e.g. familienrecht or arbeitsrecht "
            f"(default {DEFAULT_PRACTICE_AREA})"
        ),
    )
    parser.add_argument(
        "--specialist-only",
        action="store_true",
        help="Only include certified Fachanwaelte",
    )
    parser.add_argument(
        "--start-url",
        action="append",
        default=None,
        help="Direct anwalt.de search URL; repeatable. Overrides city and practice area.",
    )
    parser.add_argument(
        "--fetch-details",
        action="store_true",
        help="Visit each profile for email, website, bio, all practice areas and languages",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help=(
            "Maximum lawyers to scrape, 1 to "
            f"{MAX_RESULTS_LIMIT}; 0 is accepted by the schema and treated as "
            f"{ZERO_FALLBACK_ROWS} rows by build 1.0.10 (default {DEFAULT_MAX_RESULTS})"
        ),
    )
    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=DEFAULT_DELAY_SECONDS,
        help=(
            f"Polite delay between requests, {MIN_DELAY_SECONDS}-{MAX_DELAY_SECONDS} seconds "
            f"(default {DEFAULT_DELAY_SECONDS})"
        ),
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help=(
            f"Apify run memory in MB, {MIN_MEMORY_MB}-{MAX_MEMORY_MB} "
            f"(default {DEFAULT_MEMORY_MB})"
        ),
    )
    parser.add_argument("--token", default=None, help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without calling Apify")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    payload = build_input(
        city=args.city,
        practice_area=args.practice_area,
        specialist_only=args.specialist_only,
        start_urls=args.start_url,
        fetch_details=args.fetch_details,
        max_results=args.max_results,
        delay_seconds=args.delay_seconds,
    )
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": max_rows(payload),
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
