#!/usr/bin/env python3
"""
Offline poison-pill tests proving scripts/audit_catalog.py --public fails closed:
exits 1 and leaves existing audit outputs byte-for-byte untouched on HTTP 0,
pagination failures, HTTP/XML/JSON errors, password/WAF gates, and zero-product payloads.
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_catalog  # noqa: E402

SENTINEL_SNAPSHOT = '{"sentinel": true, "product_count": 128}\n'
SENTINEL_CSV = "handle,review_status\nsentinel-item,quarantine_review\n"
SENTINEL_REPORT = "# SENTINEL AUDIT REPORT\n"

VALID_PRODUCT = {
    "id": 1,
    "handle": "west-paw-toppl",
    "title": "West Paw Toppl",
    "vendor": "West Paw",
    "product_type": "Toy",
    "tags": [],
    "variants": [{"id": 11, "sku": "WP-1", "price": "19.95", "available": True}],
    "images": [{"id": 21, "alt": "Toppl", "src": "https://example.com/a.jpg"}],
    "body_html": "<p>Dog puzzle toy</p>",
}

VALID_COLLECTIONS = {"collections": [{"handle": "dog-beds", "title": "Dog Beds", "products_count": 1}]}

VALID_SITEMAP_INDEX = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://example.myshopify.com/sitemap_blogs_1.xml</loc></sitemap>
  <sitemap><loc>https://example.myshopify.com/sitemap_articles_1.xml</loc></sitemap>
</sitemapindex>"""

VALID_BLOGS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.myshopify.com/blogs/pet-guides</loc></url>
</urlset>"""

VALID_ARTICLES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.myshopify.com/blogs/pet-guides/guide-one</loc></url>
</urlset>"""


class TestPublicAuditFailClosed(unittest.TestCase):
    def _setup_tmp_repo(self, tmp_root: Path) -> tuple[Path, Path, Path]:
        (tmp_root / "data").mkdir(parents=True, exist_ok=True)
        (tmp_root / "drafts").mkdir(parents=True, exist_ok=True)
        (tmp_root / "docs").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "CANONICAL_TRUTH.lock.json", tmp_root / "CANONICAL_TRUTH.lock.json")

        snap_path = tmp_root / "data" / "public_store_snapshot.json"
        csv_path = tmp_root / "drafts" / "quarantine_catalog_review.csv"
        report_path = tmp_root / "docs" / "CATALOG_AUDIT_REPORT.md"

        snap_path.write_text(SENTINEL_SNAPSHOT, encoding="utf-8")
        csv_path.write_text(SENTINEL_CSV, encoding="utf-8")
        report_path.write_text(SENTINEL_REPORT, encoding="utf-8")
        return snap_path, csv_path, report_path

    def _assert_sentinels_unchanged(self, snap_path: Path, csv_path: Path, report_path: Path) -> None:
        self.assertEqual(snap_path.read_text(encoding="utf-8"), SENTINEL_SNAPSHOT)
        self.assertEqual(csv_path.read_text(encoding="utf-8"), SENTINEL_CSV)
        self.assertEqual(report_path.read_text(encoding="utf-8"), SENTINEL_REPORT)

    def _patch_paths(self, tmp_root: Path) -> contextlib.ExitStack:
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(audit_catalog, "ROOT", tmp_root))
        stack.enter_context(mock.patch.object(audit_catalog, "DRAFTS_DIR", tmp_root / "drafts"))
        stack.enter_context(mock.patch.object(audit_catalog, "QUARANTINE_CSV", tmp_root / "drafts" / "quarantine_catalog_review.csv"))
        stack.enter_context(mock.patch.object(audit_catalog, "LOCK_PATH", tmp_root / "CANONICAL_TRUTH.lock.json"))
        return stack

    def _run_failing_case(self, fake_get, expected_substring: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            snap_path, csv_path, report_path = self._setup_tmp_repo(tmp_root)
            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()
            with (
                self._patch_paths(tmp_root),
                mock.patch.object(audit_catalog, "http_get_text", side_effect=fake_get),
                contextlib.redirect_stdout(stdout_buf),
                contextlib.redirect_stderr(stderr_buf),
            ):
                rc = audit_catalog.run_public_audit("example.myshopify.com")

            self.assertEqual(rc, 1)
            self._assert_sentinels_unchanged(snap_path, csv_path, report_path)
            stderr_text = stderr_buf.getvalue()
            stdout_text = stdout_buf.getvalue()
            self.assertIn("[FAIL]", stderr_text)
            self.assertIn(expected_substring, stderr_text)
            self.assertNotIn("Complete", stdout_text + stderr_text)
            self.assertNotIn("Wrote:", stdout_text + stderr_text)

    def test_http_0_on_products_fails_closed(self) -> None:
        def fake_get(url: str, timeout: int = 20) -> tuple[int, str, str]:
            return 0, url, "offline"

        self._run_failing_case(fake_get, "HTTP 0")

    def test_http_0_on_products_page_2_fails_closed(self) -> None:
        full_page = [dict(VALID_PRODUCT, id=i, handle=f"prod-{i}") for i in range(250)]

        def fake_get(url: str, timeout: int = 20) -> tuple[int, str, str]:
            if "page=1" in url:
                return 200, url, json.dumps({"products": full_page})
            if "page=2" in url:
                return 0, url, "connection reset"
            return 200, url, "{}"

        self._run_failing_case(fake_get, "page 2 (HTTP 0)")

    def test_collections_http_0_and_http_500_fail_closed(self) -> None:
        for bad_code in (0, 500):
            with self.subTest(code=bad_code):
                def fake_get(url: str, timeout: int = 20, _code: int = bad_code) -> tuple[int, str, str]:
                    if "/products.json" in url:
                        return 200, url, json.dumps({"products": [VALID_PRODUCT]})
                    if "/collections.json" in url:
                        return _code, url, "error"
                    return 200, url, VALID_SITEMAP_INDEX

                self._run_failing_case(fake_get, f"/collections.json (HTTP {bad_code})")

    def test_sitemap_http_0_and_malformed_xml_fail_closed(self) -> None:
        cases = [
            ("http_0", lambda url: (0, url, "offline"), "/sitemap.xml (HTTP 0)"),
            ("bad_xml", lambda url: (200, url, "<sitemapindex><broken>"), "Invalid XML in /sitemap.xml"),
            ("non_sitemap", lambda url: (200, url, "<html>not a sitemap</html>"), "Unexpected non-sitemap response"),
        ]
        for label, sm_resp, expected in cases:
            with self.subTest(case=label):
                def fake_get(url: str, timeout: int = 20, _sm=sm_resp) -> tuple[int, str, str]:
                    if "/products.json" in url:
                        return 200, url, json.dumps({"products": [VALID_PRODUCT]})
                    if "/collections.json" in url:
                        return 200, url, json.dumps(VALID_COLLECTIONS)
                    if url.endswith("/sitemap.xml"):
                        return _sm(url)
                    return 200, url, VALID_BLOGS_XML

                self._run_failing_case(fake_get, expected)

    def test_child_sitemap_http_0_and_http_503_fail_closed(self) -> None:
        for bad_code in (0, 503):
            with self.subTest(code=bad_code):
                def fake_get(url: str, timeout: int = 20, _code: int = bad_code) -> tuple[int, str, str]:
                    if "/products.json" in url:
                        return 200, url, json.dumps({"products": [VALID_PRODUCT]})
                    if "/collections.json" in url:
                        return 200, url, json.dumps(VALID_COLLECTIONS)
                    if url.endswith("/sitemap.xml"):
                        return 200, url, VALID_SITEMAP_INDEX
                    if "sitemap_blogs_1.xml" in url:
                        return 200, url, VALID_BLOGS_XML
                    if "sitemap_articles_1.xml" in url:
                        return _code, url, "unavailable"
                    return 404, url, ""

                self._run_failing_case(fake_get, f"sitemap_articles_1.xml (HTTP {bad_code})")

    def test_password_gate_and_401_403_fail_closed(self) -> None:
        cases = [
            ("redirect_password", (200, "https://example.myshopify.com/password", "<html>Password</html>"), "password-protected"),
            ("http_401", (401, "https://example.myshopify.com/products.json", "Unauthorized"), "HTTP 401"),
            ("http_403", (403, "https://example.myshopify.com/products.json", "Forbidden"), "HTTP 403"),
        ]
        for label, resp, expected in cases:
            with self.subTest(case=label):
                def fake_get(url: str, timeout: int = 20, _resp=resp) -> tuple[int, str, str]:
                    return _resp

                self._run_failing_case(fake_get, expected)

    def test_non_json_responses_fail_closed(self) -> None:
        with self.subTest(endpoint="products"):
            def fake_prod(url: str, timeout: int = 20) -> tuple[int, str, str]:
                return 200, url, "<html>WAF challenge</html>"

            self._run_failing_case(fake_prod, "Non-JSON response from /products.json")

        with self.subTest(endpoint="collections"):
            def fake_col(url: str, timeout: int = 20) -> tuple[int, str, str]:
                if "/products.json" in url:
                    return 200, url, json.dumps({"products": [VALID_PRODUCT]})
                if "/collections.json" in url:
                    return 200, url, "<html>WAF challenge</html>"
                return 200, url, VALID_SITEMAP_INDEX

            self._run_failing_case(fake_col, "Non-JSON response from /collections.json")

    def test_zero_products_payload_fails_closed(self) -> None:
        def fake_get(url: str, timeout: int = 20) -> tuple[int, str, str]:
            if "/products.json" in url:
                return 200, url, json.dumps({"products": []})
            if "/collections.json" in url:
                return 200, url, json.dumps(VALID_COLLECTIONS)
            if url.endswith("/sitemap.xml"):
                return 200, url, VALID_SITEMAP_INDEX
            if "sitemap_blogs_1.xml" in url:
                return 200, url, VALID_BLOGS_XML
            if "sitemap_articles_1.xml" in url:
                return 200, url, VALID_ARTICLES_XML
            return 404, url, ""

        self._run_failing_case(fake_get, "0 products")

    def test_write_audit_outputs_rejects_bad_snapshot_directly(self) -> None:
        bad_snapshots = [
            ("non_ok_status", {"shop": "example.myshopify.com", "status": "Failed fetching /products.json (HTTP 0)", "products": [VALID_PRODUCT], "collections": [], "blog_urls": [], "collection_count": 0, "blog_url_count": 0}),
            ("zero_products", {"shop": "example.myshopify.com", "status": "OK", "products": [], "collections": [], "blog_urls": [], "collection_count": 0, "blog_url_count": 0}),
        ]
        for label, snap in bad_snapshots:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_root = Path(tmp)
                    snap_path, csv_path, report_path = self._setup_tmp_repo(tmp_root)
                    with self._patch_paths(tmp_root):
                        with self.assertRaises(ValueError):
                            audit_catalog.write_audit_outputs(snap)
                    self._assert_sentinels_unchanged(snap_path, csv_path, report_path)

    def test_cli_main_public_http_0_exits_1_and_preserves_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            snap_path, csv_path, report_path = self._setup_tmp_repo(tmp_root)
            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()
            with (
                self._patch_paths(tmp_root),
                mock.patch.object(audit_catalog, "http_get_text", return_value=(0, "https://example.myshopify.com/products.json", "offline")),
                mock.patch.object(sys, "argv", ["audit_catalog.py", "--public", "--shop", "example.myshopify.com"]),
                contextlib.redirect_stdout(stdout_buf),
                contextlib.redirect_stderr(stderr_buf),
            ):
                rc = audit_catalog.main()

            self.assertEqual(rc, 1)
            self._assert_sentinels_unchanged(snap_path, csv_path, report_path)
            self.assertIn("[FAIL]", stderr_buf.getvalue())
            self.assertIn("HTTP 0", stderr_buf.getvalue())
            self.assertNotIn("Complete", stdout_buf.getvalue() + stderr_buf.getvalue())
            self.assertNotIn("Wrote:", stdout_buf.getvalue() + stderr_buf.getvalue())

    def test_happy_path_writes_all_three_outputs(self) -> None:
        def fake_get(url: str, timeout: int = 20) -> tuple[int, str, str]:
            if "/products.json" in url:
                return 200, url, json.dumps({"products": [VALID_PRODUCT]})
            if "/collections.json" in url:
                return 200, url, json.dumps(VALID_COLLECTIONS)
            if url.endswith("/sitemap.xml"):
                return 200, url, VALID_SITEMAP_INDEX
            if "sitemap_blogs_1.xml" in url:
                return 200, url, VALID_BLOGS_XML
            if "sitemap_articles_1.xml" in url:
                return 200, url, VALID_ARTICLES_XML
            return 404, url, ""

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            snap_path, csv_path, report_path = self._setup_tmp_repo(tmp_root)
            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()
            with (
                self._patch_paths(tmp_root),
                mock.patch.object(audit_catalog, "http_get_text", side_effect=fake_get),
                contextlib.redirect_stdout(stdout_buf),
                contextlib.redirect_stderr(stderr_buf),
            ):
                rc = audit_catalog.run_public_audit("example.myshopify.com")

            self.assertEqual(rc, 0)
            self.assertEqual(stderr_buf.getvalue(), "")
            snap = json.loads(snap_path.read_text(encoding="utf-8"))
            self.assertEqual(snap["status"], "OK")
            self.assertEqual(snap["product_count"], 1)
            self.assertEqual(snap["collection_count"], 1)
            self.assertEqual(snap["blog_url_count"], 2)
            self.assertIn("west-paw-toppl", csv_path.read_text(encoding="utf-8"))
            self.assertIn("**Public Fetch Status:** OK", report_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
