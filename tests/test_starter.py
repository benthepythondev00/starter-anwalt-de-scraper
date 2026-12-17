import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import anwalt_cli  # noqa: E402

SAMPLE_INPUT = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
SAMPLE = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
RAW_ROWS = [
    {key: row[key] for key in anwalt_cli.ACTOR_FIELDS if key in row}
    for row in SAMPLE
]

DETAIL_ROW = {
    "slug": "detail-lawyer",
    "url": "https://www.anwalt.de/detail-lawyer",
    "title": "Fachanwalt",
    "name": "Detail Lawyer",
    "is_specialist": True,
    "law_firm": "Kanzlei Detail GmbH",
    "address": "Hauptstr. 5, 10115 Berlin",
    "phone": "+49 30 1234567",
    "practice_areas": ["Arbeitsrecht", "Familienrecht"],
    "rating": 3.7,
    "review_count": 18,
    "distance_km": 1.2,
    "last_review_excerpt": "Gute Beratung.",
    "search_city": "Berlin",
    "search_practice_area": "arbeitsrecht",
    "scraped_at": "2026-12-17T00:00:00+00:00",
    "email": "mail@Kanzlei-Detail.de",
    "website": "https://WWW.Kanzlei-Detail.de/impressum",
    "bio": "Bio text",
    "all_practice_areas": ["Arbeitsrecht", "Familienrecht", "Strafrecht"],
    "languages": ["Deutsch", "Englisch"],
}

DUPLICATE_ROW = {
    **DETAIL_ROW,
    "phone": "",
    "practice_areas": ["Strafrecht"],
    "rating": None,
    "review_count": 18,
}

MISSING_ROW = {
    "slug": None,
    "url": "https://www.anwalt.de/Foo-Bar/",
    "title": None,
    "name": "",
    "is_specialist": None,
    "law_firm": "",
    "address": "",
    "phone": "",
    "practice_areas": [],
    "rating": None,
    "review_count": None,
    "distance_km": None,
    "last_review_excerpt": None,
    "search_city": " Hamburg ",
    "search_practice_area": "",
    "scraped_at": None,
}

SENTINEL = {
    "status": "no_results",
    "message": "The run finished and found no results for this input.",
}


def run_cli(cmd):
    env = dict(os.environ)
    env.update(
        {
            "IE_DISABLE_FUNNEL_FORWARD": "1",
            "IE_FUNNEL_STEP_URL": "http://127.0.0.1:9/qa-isolated",
            "IE_PUBLIC_CAPTURE_URL": "http://127.0.0.1:9/qa-isolated",
        }
    )
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, env=env)


class AnwaltStarterTests(unittest.TestCase):
    def test_build_input_and_clamping(self) -> None:
        self.assertEqual(
            anwalt_cli.build_input(),
            {
                "city": "Berlin",
                "practiceArea": "familienrecht",
                "specialistOnly": False,
                "fetchDetails": False,
                "maxResults": 3,
                "delaySeconds": 1.5,
                "proxyConfiguration": {
                    "useApifyProxy": True,
                    "apifyProxyGroups": ["RESIDENTIAL"],
                    "apifyProxyCountry": "DE",
                },
            },
        )
        self.assertEqual(
            anwalt_cli.build_input(
                city="  München  ",
                practice_area=" Familienrecht ",
                max_results="5000",
                delay_seconds="0.1",
            ),
            {
                "city": "München",
                "practiceArea": "familienrecht",
                "specialistOnly": False,
                "fetchDetails": False,
                "maxResults": 5000,
                "delaySeconds": 0.5,
                "proxyConfiguration": {
                    "useApifyProxy": True,
                    "apifyProxyGroups": ["RESIDENTIAL"],
                    "apifyProxyCountry": "DE",
                },
            },
        )
        blank = anwalt_cli.build_input(city=" ", practice_area="")
        self.assertNotIn("city", blank)
        self.assertNotIn("practiceArea", blank)
        self.assertEqual(blank["maxResults"], 3)

        with_urls = anwalt_cli.build_input(
            city="Berlin",
            practice_area="familienrecht",
            start_urls=[
                "  https://www.anwalt.de/anwaelte?ort=Berlin  ",
                "https://www.anwalt.de/anwaelte?ort=Berlin",
                "",
            ],
            specialist_only=True,
            fetch_details=True,
            max_results=5,
            delay_seconds=2,
        )
        self.assertEqual(
            with_urls,
            {
                "startUrls": ["https://www.anwalt.de/anwaelte?ort=Berlin"],
                "specialistOnly": True,
                "fetchDetails": True,
                "maxResults": 5,
                "delaySeconds": 2.0,
                "proxyConfiguration": {
                    "useApifyProxy": True,
                    "apifyProxyGroups": ["RESIDENTIAL"],
                    "apifyProxyCountry": "DE",
                },
            },
        )
        self.assertEqual(
            anwalt_cli.build_input(start_urls="https://www.anwalt.de/anwaelte?ort=Hamburg")[
                "startUrls"
            ],
            ["https://www.anwalt.de/anwaelte?ort=Hamburg"],
        )

        self.assertEqual(anwalt_cli.build_input(max_results=0)["maxResults"], 0)
        self.assertEqual(anwalt_cli.build_input(max_results=-4)["maxResults"], 1)
        self.assertEqual(anwalt_cli.build_input(max_results=6000)["maxResults"], 5000)
        self.assertEqual(anwalt_cli.build_input(max_results="7")["maxResults"], 7)
        self.assertEqual(anwalt_cli.build_input(max_results="abc")["maxResults"], 3)
        self.assertEqual(anwalt_cli.build_input(max_results=True)["maxResults"], 3)
        self.assertEqual(anwalt_cli.build_input(max_results=None)["maxResults"], 3)
        self.assertEqual(anwalt_cli.build_input(max_results=10.9)["maxResults"], 10)

        self.assertEqual(anwalt_cli.build_input(delay_seconds=0)["delaySeconds"], 0.5)
        self.assertEqual(anwalt_cli.build_input(delay_seconds=20)["delaySeconds"], 10.0)
        self.assertEqual(anwalt_cli.build_input(delay_seconds="2.5")["delaySeconds"], 2.5)
        self.assertEqual(anwalt_cli.build_input(delay_seconds="abc")["delaySeconds"], 1.5)
        self.assertEqual(anwalt_cli.build_input(delay_seconds=True)["delaySeconds"], 1.5)
        self.assertEqual(anwalt_cli.build_input(delay_seconds=None)["delaySeconds"], 1.5)

    def test_effective_rows_and_cap(self) -> None:
        default = anwalt_cli.build_input()
        self.assertEqual(anwalt_cli.max_rows(default), 3)
        self.assertEqual(anwalt_cli.effective_max_results(default), 3)
        self.assertAlmostEqual(anwalt_cli.estimate_cap(default), 0.07505, places=6)

        one = anwalt_cli.build_input(max_results=1)
        self.assertAlmostEqual(anwalt_cli.estimate_cap(one), 0.02505, places=6)

        ten = anwalt_cli.build_input(max_results=10)
        self.assertAlmostEqual(anwalt_cli.estimate_cap(ten), 0.25005, places=6)

        zero = anwalt_cli.build_input(max_results=0)
        self.assertEqual(anwalt_cli.max_rows(zero), 100)
        self.assertEqual(anwalt_cli.effective_max_results(zero), 100)
        self.assertAlmostEqual(anwalt_cli.estimate_cap(zero), 2.50005, places=6)

        many = anwalt_cli.build_input(max_results=5000)
        self.assertEqual(anwalt_cli.max_rows(many), 5000)
        self.assertAlmostEqual(anwalt_cli.estimate_cap(many), 125.00005, places=6)

        self.assertAlmostEqual(
            anwalt_cli.estimate_cap(default, memory_mb=1024),
            0.07505,
            places=6,
        )
        self.assertAlmostEqual(
            anwalt_cli.estimate_cap(default, memory_mb=2048),
            0.0751,
            places=6,
        )
        self.assertEqual(
            anwalt_cli.effective_max_results({"maxResults": None}),
            3,
        )
        self.assertEqual(
            anwalt_cli.effective_max_results({"maxResults": 99999}),
            5000,
        )

        url = anwalt_cli.build_run_url(
            max_charge_usd=0.07505, timeout_secs=600, memory_mb=512
        )
        self.assertIn(
            "/acts/benthepythondev~anwalt-de-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.07505", url)
        self.assertIn("timeout=600", url)
        self.assertIn("memory=512", url)
        self.assertIn(
            "maxTotalChargeUsd=0.07510",
            anwalt_cli.build_run_url(max_charge_usd=0.0751, memory_mb=2048),
        )

    def test_contact_and_url_helpers(self) -> None:
        self.assertEqual(anwalt_cli.host("https://WWW.Anwalt.de/foo"), "www.anwalt.de")
        self.assertEqual(anwalt_cli.host("HTTP://Example.COM:8080/path"), "example.com")
        self.assertEqual(anwalt_cli.host("kanzlei-knebel.de"), "kanzlei-knebel.de")
        for bad in (None, "", "  ", "not a url", "ftp://example.com/x", "javascript:alert(1)"):
            self.assertIsNone(anwalt_cli.host(bad), bad)

        self.assertEqual(
            anwalt_cli.email_domain("Kontakt@Kanzlei-Knebel.de"),
            "kanzlei-knebel.de",
        )
        self.assertEqual(anwalt_cli.email_domain("a@b"), "b")
        self.assertEqual(anwalt_cli.email_domain("a@b@c.de"), "c.de")
        for bad in (None, "", "bad", "a b@c.de", "a@", "@b.de"):
            self.assertIsNone(anwalt_cli.email_domain(bad), bad)

        self.assertEqual(anwalt_cli.phone_digits("+49 89 514 699 45"), "498951469945")
        self.assertEqual(anwalt_cli.phone_digits("(030) 604-3236"), "0306043236")
        for bad in (None, "", "abc"):
            self.assertIsNone(anwalt_cli.phone_digits(bad), bad)

        self.assertEqual(
            anwalt_cli.postal_code("Ingolstädter Str. 22, 86633 Neuburg an der Donau"),
            "86633",
        )
        self.assertEqual(anwalt_cli.postal_code("12353 Berlin"), "12353")
        self.assertEqual(anwalt_cli.postal_code("88045 Friedrichshafen"), "88045")
        for bad in (None, "", "abc", "123456", "1234"):
            self.assertIsNone(anwalt_cli.postal_code(bad), bad)

        self.assertEqual(anwalt_cli.rating_band(4.5), "high")
        self.assertEqual(anwalt_cli.rating_band(5), "high")
        self.assertEqual(anwalt_cli.rating_band("4.49"), "mid")
        self.assertEqual(anwalt_cli.rating_band(3.5), "mid")
        self.assertEqual(anwalt_cli.rating_band(3.49), "low")
        self.assertEqual(anwalt_cli.rating_band(0), "low")
        for bad in (None, "not", True, float("nan"), float("inf")):
            self.assertIsNone(anwalt_cli.rating_band(bad), bad)

        self.assertEqual(anwalt_cli.profile_key({"slug": "Karina-Tischler"}), "karina-tischler")
        self.assertEqual(
            anwalt_cli.profile_key({"url": "https://www.anwalt.de/Isabel-Fritsch/"}),
            "isabel-fritsch",
        )
        self.assertEqual(
            anwalt_cli.profile_key({"url": "https://www.anwalt.de/foo%20bar"}),
            "foo bar",
        )
        for bad in ({}, {"url": "not a url"}, {"url": "https://www.anwalt.de/"}):
            self.assertIsNone(anwalt_cli.profile_key(bad), bad)

    def test_normalize_rows_adds_fields_and_totals(self) -> None:
        normalized = anwalt_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(normalized, SAMPLE)
        first = normalized[0]
        self.assertEqual(first["profile_key"], "karina-tischler")
        self.assertEqual(first["primary_practice_area"], "Strafrecht")
        self.assertEqual(first["practice_area_count"], 2)
        self.assertTrue(first["has_phone"])
        self.assertFalse(first["has_address"])
        self.assertFalse(first["has_email"])
        self.assertFalse(first["has_website"])
        self.assertEqual(first["phone_digits"], "498951469945")
        self.assertIsNone(first["email_domain"])
        self.assertIsNone(first["website_host"])
        self.assertIsNone(first["postal_code"])
        self.assertEqual(first["rating_band"], "high")
        self.assertEqual(first["search_city_key"], "berlin")
        self.assertEqual(first["search_practice_area_key"], "familienrecht")
        self.assertFalse(first["has_details"])
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_profiles"], 3)
        self.assertEqual(first["specialist_count"], 2)
        self.assertEqual(first["with_phone_count"], 3)
        self.assertEqual(first["with_address_count"], 2)
        self.assertEqual(first["with_email_count"], 0)
        self.assertEqual(first["with_website_count"], 0)
        self.assertEqual(first["with_rating_count"], 3)
        self.assertEqual(first["with_details_count"], 0)
        self.assertEqual(first["avg_rating"], 4.97)
        self.assertEqual(first["total_reviews"], 322)
        self.assertEqual(first["unique_firms"], 2)
        self.assertEqual(first["unique_search_cities"], 1)
        self.assertEqual(first["practice_area_rows"], 3)
        self.assertEqual(first["top_practice_area"], "Migrationsrecht")
        self.assertEqual(normalized[1]["postal_code"], "86633")
        self.assertEqual(normalized[2]["postal_code"], "12353")
        self.assertTrue(normalized[2]["has_address"])

        edge = anwalt_cli.normalize_rows([DETAIL_ROW, DUPLICATE_ROW, MISSING_ROW])
        self.assertEqual(edge[0]["records_returned"], 3)
        self.assertEqual(edge[0]["unique_profiles"], 2)
        self.assertEqual(edge[0]["specialist_count"], 2)
        self.assertEqual(edge[0]["with_phone_count"], 1)
        self.assertEqual(edge[0]["with_address_count"], 2)
        self.assertEqual(edge[0]["with_email_count"], 2)
        self.assertEqual(edge[0]["with_website_count"], 2)
        self.assertEqual(edge[0]["with_rating_count"], 1)
        self.assertEqual(edge[0]["with_details_count"], 2)
        self.assertEqual(edge[0]["avg_rating"], 3.7)
        self.assertEqual(edge[0]["total_reviews"], 36)
        self.assertEqual(edge[0]["unique_firms"], 1)
        self.assertEqual(edge[0]["unique_search_cities"], 2)
        self.assertEqual(edge[0]["practice_area_rows"], 2)
        self.assertEqual(edge[0]["top_practice_area"], "Arbeitsrecht")
        self.assertEqual(edge[0]["email_domain"], "kanzlei-detail.de")
        self.assertEqual(edge[0]["website_host"], "www.kanzlei-detail.de")
        self.assertEqual(edge[0]["postal_code"], "10115")
        self.assertEqual(edge[0]["rating_band"], "mid")
        self.assertEqual(edge[0]["phone_digits"], "49301234567")
        self.assertTrue(edge[0]["has_details"])
        self.assertEqual(edge[1]["profile_key"], "detail-lawyer")
        self.assertIsNone(edge[1]["phone_digits"])
        self.assertIsNone(edge[1]["rating_band"])
        self.assertTrue(edge[1]["has_details"])
        self.assertFalse(edge[1]["has_phone"])
        self.assertEqual(edge[2]["profile_key"], "foo-bar")
        self.assertEqual(edge[2]["search_city_key"], "hamburg")
        self.assertIsNone(edge[2]["search_practice_area_key"])
        self.assertIsNone(edge[2]["primary_practice_area"])
        self.assertEqual(edge[2]["practice_area_count"], 0)
        self.assertFalse(edge[2]["has_details"])

        self.assertEqual(anwalt_cli.normalize_rows([SENTINEL]), [])
        self.assertEqual(anwalt_cli.normalize_rows([]), [])
        self.assertEqual(anwalt_cli.normalize_rows(["bad", None, 3]), [])
        malformed = anwalt_cli.normalize_rows([{"not": "a row"}])
        self.assertEqual(malformed[0]["records_returned"], 1)
        self.assertIsNone(malformed[0]["profile_key"])
        self.assertIsNone(malformed[0]["avg_rating"])
        self.assertIsNone(malformed[0]["top_practice_area"])
        self.assertFalse(malformed[0]["has_phone"])
        self.assertEqual(anwalt_cli.normalize_row(SENTINEL), None)
        self.assertEqual(anwalt_cli.normalize_row(RAW_ROWS[0])["profile_key"], "karina-tischler")
        self.assertEqual(anwalt_cli.summarize(normalized), "3 lawyer record(s), 3 with phone, 2 with address, 0 with email")
        self.assertEqual(anwalt_cli.summarize([]), "0 lawyer records returned")

    def test_csv_output(self) -> None:
        rows = anwalt_cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lawyers.csv"
            anwalt_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(
            list(parsed[0].keys()),
            anwalt_cli.ACTOR_FIELDS + anwalt_cli.DERIVED_FIELDS,
        )
        self.assertEqual(parsed[0]["slug"], "karina-tischler")
        self.assertEqual(parsed[0]["is_specialist"], "false")
        self.assertEqual(parsed[0]["practice_areas"], "Strafrecht; Migrationsrecht")
        self.assertEqual(parsed[0]["has_phone"], "true")
        self.assertEqual(parsed[0]["has_address"], "false")
        self.assertEqual(parsed[0]["phone_digits"], "498951469945")
        self.assertEqual(parsed[0]["rating_band"], "high")
        self.assertEqual(parsed[0]["email"], "")
        self.assertEqual(parsed[0]["records_returned"], "3")
        self.assertEqual(parsed[0]["avg_rating"], "4.97")
        self.assertEqual(parsed[0]["top_practice_area"], "Migrationsrecht")
        self.assertEqual(parsed[2]["is_specialist"], "true")
        self.assertEqual(parsed[2]["postal_code"], "12353")
        self.assertEqual(parsed[2]["review_count"], "296")
        self.assertEqual(parsed[2]["has_email"], "false")
        self.assertIn("Schadensersatzrecht & Schmerzensgeldrecht", parsed[2]["practice_areas"])

        detail_rows = anwalt_cli.normalize_rows([DETAIL_ROW])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "detail.csv"
            anwalt_cli.write_csv(detail_rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                detail_parsed = list(csv.DictReader(handle))
        self.assertEqual(detail_parsed[0]["email"], "mail@Kanzlei-Detail.de")
        self.assertEqual(detail_parsed[0]["email_domain"], "kanzlei-detail.de")
        self.assertEqual(detail_parsed[0]["website_host"], "www.kanzlei-detail.de")
        self.assertEqual(detail_parsed[0]["languages"], "Deutsch; Englisch")
        self.assertEqual(detail_parsed[0]["all_practice_areas"], "Arbeitsrecht; Familienrecht; Strafrecht")
        self.assertEqual(detail_parsed[0]["has_details"], "true")

    def test_dry_run_and_cli_parity(self) -> None:
        py = run_cli([sys.executable, "python/anwalt_cli.py", "--dry-run"])
        node = run_cli(["node", "node/anwalt_cli.mjs", "--dry-run"])
        self.assertEqual(py.returncode, 0, py.stderr)
        self.assertEqual(node.returncode, 0, node.stderr)
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(py_payload["input"], SAMPLE_INPUT)
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.07505, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.07505, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 3)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.07505", py_payload["url"])

        args = [
            "--city",
            "München",
            "--practice-area",
            "Arbeitsrecht",
            "--specialist-only",
            "--fetch-details",
            "--max-results",
            "10",
            "--delay-seconds",
            "2.5",
            "--max-charge",
            "0.5",
            "--timeout",
            "120",
            "--memory",
            "1024",
            "--dry-run",
        ]
        py = run_cli([sys.executable, "python/anwalt_cli.py", *args])
        node = run_cli(["node", "node/anwalt_cli.mjs", *args])
        self.assertEqual(py.returncode, 0, py.stderr)
        self.assertEqual(node.returncode, 0, node.stderr)
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(
            py_payload["input"],
            {
                "city": "München",
                "practiceArea": "arbeitsrecht",
                "specialistOnly": True,
                "fetchDetails": True,
                "maxResults": 10,
                "delaySeconds": 2.5,
                "proxyConfiguration": {
                    "useApifyProxy": True,
                    "apifyProxyGroups": ["RESIDENTIAL"],
                    "apifyProxyCountry": "DE",
                },
            },
        )
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.5, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.25005, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 10)
        self.assertIn("maxTotalChargeUsd=0.50000", py_payload["url"])
        self.assertIn("timeout=120", py_payload["url"])
        self.assertIn("memory=1024", py_payload["url"])

        url_args = [
            "--start-url",
            "https://www.anwalt.de/anwaelte?ort=Berlin",
            "--start-url",
            "https://www.anwalt.de/anwaelte?ort=Hamburg",
            "--max-results",
            "0",
            "--dry-run",
        ]
        py = run_cli([sys.executable, "python/anwalt_cli.py", *url_args])
        node = run_cli(["node", "node/anwalt_cli.mjs", *url_args])
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(
            py_payload["input"],
            {
                "startUrls": [
                    "https://www.anwalt.de/anwaelte?ort=Berlin",
                    "https://www.anwalt.de/anwaelte?ort=Hamburg",
                ],
                "specialistOnly": False,
                "fetchDetails": False,
                "maxResults": 0,
                "delaySeconds": 1.5,
                "proxyConfiguration": {
                    "useApifyProxy": True,
                    "apifyProxyGroups": ["RESIDENTIAL"],
                    "apifyProxyCountry": "DE",
                },
            },
        )
        self.assertEqual(py_payload["estimated_max_rows"], 100)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 2.50005, places=6)
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 2.50005, places=6)

        blank_args = ["--city", "", "--practice-area", "", "--dry-run"]
        py = run_cli([sys.executable, "python/anwalt_cli.py", *blank_args])
        node = run_cli(["node", "node/anwalt_cli.mjs", *blank_args])
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertNotIn("city", py_payload["input"])
        self.assertNotIn("practiceArea", py_payload["input"])

    def test_cli_errors(self) -> None:
        error_cmds = [
            [sys.executable, "python/anwalt_cli.py", "--memory", "128", "--dry-run"],
            ["node", "node/anwalt_cli.mjs", "--memory", "128", "--dry-run"],
            [sys.executable, "python/anwalt_cli.py", "--memory", "8192", "--dry-run"],
            ["node", "node/anwalt_cli.mjs", "--memory", "8192", "--dry-run"],
            [sys.executable, "python/anwalt_cli.py", "--max-charge", "0", "--dry-run"],
            ["node", "node/anwalt_cli.mjs", "--max-charge", "0", "--dry-run"],
            [sys.executable, "python/anwalt_cli.py", "--max-results", "abc", "--dry-run"],
            ["node", "node/anwalt_cli.mjs", "--max-results", "abc", "--dry-run"],
            [sys.executable, "python/anwalt_cli.py", "--delay-seconds", "abc", "--dry-run"],
            ["node", "node/anwalt_cli.mjs", "--delay-seconds", "abc", "--dry-run"],
            [sys.executable, "python/anwalt_cli.py", "--unknown", "--dry-run"],
            ["node", "node/anwalt_cli.mjs", "--unknown", "--dry-run"],
            [sys.executable, "python/anwalt_cli.py", "--city"],
            ["node", "node/anwalt_cli.mjs", "--city"],
        ]
        for cmd in error_cmds:
            result = run_cli(cmd)
            self.assertEqual(result.returncode, 2, f"{cmd}: {result.stderr}")
            self.assertTrue(
                "Input error" in result.stderr
                or "invalid int" in result.stderr
                or "invalid float" in result.stderr
                or "expected one argument" in result.stderr
                or "argument --city" in result.stderr
                or "unrecognized arguments" in result.stderr
                or "unknown option" in result.stderr,
                f"{cmd}: {result.stderr}",
            )
        env = {
            key: value
            for key, value in os.environ.items()
            if key not in ("APIFY_TOKEN", "IE_APIFY_TOKEN")
        }
        env.update(
            {
                "IE_DISABLE_FUNNEL_FORWARD": "1",
                "IE_FUNNEL_STEP_URL": "http://127.0.0.1:9/qa-isolated",
                "IE_PUBLIC_CAPTURE_URL": "http://127.0.0.1:9/qa-isolated",
            }
        )
        for cmd in (
            [sys.executable, "python/anwalt_cli.py"],
            ["node", "node/anwalt_cli.mjs"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Missing APIFY_TOKEN", result.stderr)
        for cmd in (
            [sys.executable, "python/anwalt_cli.py", "--help"],
            ["node", "node/anwalt_cli.mjs", "--help"],
        ):
            result = run_cli(cmd)
            self.assertEqual(result.returncode, 0)
            self.assertIn("anwalt-de-scraper", result.stdout)

    def test_sample_output_and_snapshot_contract(self) -> None:
        self.assertEqual(
            SAMPLE_INPUT,
            {
                "city": "Berlin",
                "practiceArea": "familienrecht",
                "specialistOnly": False,
                "fetchDetails": False,
                "maxResults": 3,
                "delaySeconds": 1.5,
                "proxyConfiguration": {
                    "useApifyProxy": True,
                    "apifyProxyGroups": ["RESIDENTIAL"],
                    "apifyProxyCountry": "DE",
                },
            },
        )
        self.assertEqual(len(SAMPLE), 3)
        self.assertEqual(
            [row["slug"] for row in SAMPLE],
            ["karina-tischler", "isabel-fritsch", "kanzleibuchholz"],
        )
        self.assertEqual([row["is_specialist"] for row in SAMPLE], [False, True, True])
        self.assertEqual([row["rating"] for row in SAMPLE], [5, 5, 4.9])
        self.assertEqual([row["review_count"] for row in SAMPLE], [2, 24, 296])
        self.assertEqual(
            [row.get("postal_code") for row in SAMPLE],
            [None, "86633", "12353"],
        )
        self.assertEqual(SAMPLE[0]["avg_rating"], 4.97)
        self.assertEqual(SAMPLE[0]["total_reviews"], 322)
        self.assertEqual(SAMPLE[0]["records_returned"], 3)
        snapshot = json.loads(
            (ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8")
        )
        self.assertEqual(snapshot["actor"]["id"], "TTswceWAOotpPWkvl")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/anwalt-de-scraper")
        self.assertEqual(
            snapshot["actor"]["title"],
            "⚖️ Anwalt.de Scraper - German Lawyer Leads & Contacts",
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["DIAMOND"], 0.000035, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.025, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.02, places=7
        )
        self.assertEqual(
            set(snapshot["pricing"]["apify-default-dataset-item"]),
            {"FREE", "BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"},
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.0175, places=7
        )
        self.assertEqual(snapshot["storeOffer"], "from $20.00 / 1,000 lawyers")
        self.assertEqual(snapshot["source"]["maxResultsMax"], 5000)
        self.assertEqual(snapshot["source"]["zeroMaxResultsFallback"], 100)
        self.assertEqual(snapshot["source"]["delaySecondsMin"], 0.5)
        self.assertEqual(snapshot["source"]["delaySecondsMax"], 10)
        self.assertEqual(
            snapshot["source"]["detailFields"],
            ["email", "website", "bio", "all_practice_areas", "languages"],
        )
        self.assertEqual(snapshot["sampleRun"]["runId"], "pZgcwNRNrLzt8KzGB")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "URkCEHzB0nyr5Sf4a")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.10")
        self.assertEqual(
            snapshot["sampleRun"]["chargedEventCounts"],
            {"apify-default-dataset-item": 3, "apify-actor-start": 1},
        )
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 4096)
        self.assertEqual(snapshot["defaultRunOptions"]["timeoutSecs"], 3600)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads(
            (ROOT / "schema/input-schema.json").read_text(encoding="utf-8")
        )
        properties = input_schema["properties"]
        self.assertEqual(properties["city"]["default"], "Berlin")
        self.assertEqual(properties["city"]["prefill"], "Berlin")
        self.assertEqual(properties["practiceArea"]["default"], "familienrecht")
        self.assertEqual(properties["practiceArea"]["prefill"], "familienrecht")
        self.assertFalse(properties["specialistOnly"]["default"])
        self.assertFalse(properties["fetchDetails"]["default"])
        self.assertEqual(properties["maxResults"]["default"], 3)
        self.assertEqual(properties["maxResults"]["prefill"], 3)
        self.assertEqual(properties["maxResults"]["minimum"], 0)
        self.assertEqual(properties["maxResults"]["maximum"], 5000)
        self.assertEqual(properties["delaySeconds"]["default"], 1.5)
        self.assertEqual(properties["delaySeconds"]["minimum"], 0.5)
        self.assertEqual(properties["delaySeconds"]["maximum"], 10)
        self.assertEqual(
            properties["proxyConfiguration"]["default"],
            {
                "useApifyProxy": True,
                "apifyProxyGroups": ["RESIDENTIAL"],
                "apifyProxyCountry": "DE",
            },
        )
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads(
            (ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("overview", dataset_schema["views"])
        output_schema = json.loads(
            (ROOT / "schema/output-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("results", output_schema["properties"])

    def test_readme_skill_llms_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/anwalt-de-scraper",
            "python/anwalt_cli.py",
            "node/anwalt_cli.mjs",
            "maxTotalChargeUsd",
            "city",
            "practiceArea",
            "fetchDetails",
            "startUrls",
            "specialistOnly",
            "maxResults",
            "email",
            "postal_code",
            "profile_key",
            "top_practice_area",
            "memory=512",
            "0.07505",
            "0.02505",
            "0.25005",
            "2.50005",
            "125.00005",
            "pZgcwNRNrLzt8KzGB",
            "URkCEHzB0nyr5Sf4a",
            "Karina Tischler",
            "anwalt.de",
        ):
            self.assertIn(needle, readme)
        skill = (
            ROOT / "skills/anwalt-de-scraper-starter/SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: anwalt-de-scraper-starter\n"))
        for needle in (
            "https://apify.com/benthepythondev/anwalt-de-scraper",
            "fetchDetails",
            "profile_key",
            "postal_code",
            "0.07505",
            "pZgcwNRNrLzt8KzGB",
        ):
            self.assertIn(needle, skill)
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        for needle in (
            "Anwalt.de Scraper",
            "maxResults",
            "practiceArea",
            "fetchDetails",
            "no_results",
            "anwalt-de-scraper",
            "profile_key",
            "pZgcwNRNrLzt8KzGB",
            "0.07505",
        ):
            self.assertIn(needle, llms)
        research = (ROOT / "docs/starter-research.md").read_text(encoding="utf-8")
        for needle in (
            "TTswceWAOotpPWkvl",
            "iiphantom/brak-german-lawyers-scraper",
            "skdatalabs/anwaltauskunft-de-german-lawyers-scraper",
            "scrapers_lat/germany-lawyers-brak-scraper",
            "scrapersdelight/brav-rechtsanwaltsregister-scraper",
            "jungle_synthesizer/bravsearch-brak-de-lawyer-register-scraper",
            "Everything works perfect so far",
            "0.025",
        ):
            self.assertIn(needle, research)


if __name__ == "__main__":
    unittest.main()
