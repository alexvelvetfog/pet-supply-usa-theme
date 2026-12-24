#!/usr/bin/env python3
"""Offline unit tests for Slice 10 dynamic live brands & pre-upload store parity gate."""
from __future__ import annotations

import copy
import json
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
import validate_theme  # noqa: E402


def _make_clean_tmp_repo(tmp_root: Path) -> None:
    (tmp_root / "sections").mkdir()
    (tmp_root / "templates").mkdir()
    (tmp_root / "docs").mkdir()
    (tmp_root / "CANONICAL_TRUTH.lock.json").write_text(
        json.dumps(
            {
                "trusted_brands": {
                    "status": "verified_locked",
                    "strategy": "dynamic_live_shop_vendors",
                    "hardcoded_brand_highlights_allowed": False,
                    "excluded_vendors": [],
                }
            }
        ),
        encoding="utf-8",
    )
    (tmp_root / "sections" / "trusted-brands.liquid").write_text(
        "{% for v in shop.vendors %}<a href='{{ v | url_for_vendor }}'>{{ v }}</a>{% endfor %}",
        encoding="utf-8",
    )
    (tmp_root / "templates" / "index.json").write_text(
        json.dumps(
            {
                "sections": {
                    "trusted_brands": {
                        "type": "trusted-brands",
                        "blocks": {},
                        "block_order": [],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    (tmp_root / "docs" / "llms.txt").write_text(
        "## Brands We Carry\n- Live vendors from shop.vendors.\n",
        encoding="utf-8",
    )


def _run_trusted_brands_check(tmp_root: Path) -> tuple[list[str], list[str]]:
    orig_root = validate_theme.ROOT
    orig_errors = list(validate_theme.ERRORS)
    orig_passed = list(validate_theme.PASSED)
    try:
        validate_theme.ROOT = tmp_root
        validate_theme.ERRORS.clear()
        validate_theme.PASSED.clear()
        validate_theme.check_trusted_brands_grounding()
        return list(validate_theme.ERRORS), list(validate_theme.PASSED)
    finally:
        validate_theme.ROOT = orig_root
        validate_theme.ERRORS[:] = orig_errors
        validate_theme.PASSED[:] = orig_passed


def _make_parity_fixtures() -> tuple[dict, dict, list[dict]]:
    lock = {
        "trusted_brands": {
            "status": "verified_locked",
            "strategy": "dynamic_live_shop_vendors",
        },
        "catalog_and_content_architecture": {
            "canonical_blog_handle": "pet-guides",
            "canonical_collection_handles": ["dog-beds", "toys"],
            "canonical_article_handles": ["guide-one", "guide-two"],
        },
    }
    guides = [
        {
            "handle": "guide-one",
            "featured_product_handles": ["prod-a"],
            "comparison_rows": [{"product_url": "/products/prod-b"}],
            "body_html": '<p>See <a href="/products/prod-a">A</a> and <a href="/products/prod-b">B</a></p>',
        },
        {
            "handle": "guide-two",
            "featured_product_handles": ["prod-b"],
            "comparison_rows": [],
            "body_html": "",
        },
    ]
    snapshot = {
        "status": "OK",
        "products": [
            {"handle": "prod-a", "vendor": "Vendor Alpha"},
            {"handle": "prod-b", "vendor": "Vendor Beta"},
        ],
        "collections": [
            {"handle": "dog-beds"},
            {"handle": "toys"},
        ],
        "blog_urls": [
            "https://petssupplyusa.myshopify.com/blogs/pet-guides",
            "https://petssupplyusa.myshopify.com/blogs/pet-guides/guide-one",
            "https://petssupplyusa.myshopify.com/blogs/pet-guides/guide-two",
        ],
    }
    return snapshot, lock, guides


class TestDynamicBrandsGrounding(unittest.TestCase):
    def test_real_repo_passes_trusted_brands_grounding(self) -> None:
        errors, passed = _run_trusted_brands_check(ROOT)
        self.assertEqual(errors, [])
        self.assertTrue(any("shop.vendors" in p for p in passed))

    def test_rejects_hardcoded_brand_in_section(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "sections" / "footer.liquid").write_text(
                "<p>We carry West Paw products.</p>",
                encoding="utf-8",
            )
            errors, _ = _run_trusted_brands_check(tmp_root)
            self.assertTrue(
                any("sections/footer.liquid" in e and "West Paw" in e for e in errors),
                f"Expected West Paw violation, got: {errors}",
            )

    def test_rejects_hardcoded_brand_in_llms_txt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "docs" / "llms.txt").write_text(
                "## Brands\n- Farm To Pet treats\n",
                encoding="utf-8",
            )
            errors, _ = _run_trusted_brands_check(tmp_root)
            self.assertTrue(
                any("docs/llms.txt" in e and "Farm To Pet" in e for e in errors),
                f"Expected Farm To Pet violation, got: {errors}",
            )

    def test_rejects_hardcoded_vendor_query_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "sections" / "promo.liquid").write_text(
                '<a href="/collections/vendors?q=West+Paw">Shop</a>',
                encoding="utf-8",
            )
            errors, _ = _run_trusted_brands_check(tmp_root)
            self.assertTrue(
                any("/collections/vendors?q=" in e for e in errors),
                f"Expected vendor query URL violation, got: {errors}",
            )

    def test_rejects_missing_shop_vendors_or_url_for_vendor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "sections" / "trusted-brands.liquid").write_text(
                "<section>Static markup only</section>",
                encoding="utf-8",
            )
            errors, _ = _run_trusted_brands_check(tmp_root)
            self.assertTrue(
                any("shop.vendors" in e and "url_for_vendor" in e for e in errors),
                f"Expected missing dynamic tokens violation, got: {errors}",
            )

    def test_rejects_non_empty_trusted_brands_blocks_in_index_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "templates" / "index.json").write_text(
                json.dumps(
                    {
                        "sections": {
                            "trusted_brands": {
                                "type": "trusted-brands",
                                "blocks": {"b1": {"type": "brand", "settings": {"name": "Alpha"}}},
                                "block_order": ["b1"],
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            errors, _ = _run_trusted_brands_check(tmp_root)
            self.assertTrue(
                any("empty blocks and block_order" in e for e in errors),
                f"Expected non-empty blocks violation, got: {errors}",
            )


class TestStoreParityGate(unittest.TestCase):
    def test_clean_snapshot_passes_all_checks(self) -> None:
        snapshot, lock, guides = _make_parity_fixtures()
        checks = audit_catalog.evaluate_store_parity(snapshot, lock, guides)
        self.assertEqual([c for c in checks if c[0] != "PASS"], [])
        self.assertEqual(len(checks), 5)

    def test_fails_when_store_unreachable_or_zero_products(self) -> None:
        snapshot, lock, guides = _make_parity_fixtures()
        snapshot["status"] = "Failed fetching /products.json (HTTP 0)"
        snapshot["products"] = []
        checks = audit_catalog.evaluate_store_parity(snapshot, lock, guides)
        by_name = {name: (st, det) for st, name, det in checks}
        self.assertEqual(by_name["Storefront Reachability"][0], "FAIL")
        self.assertEqual(by_name["Live Vendors / Dynamic Brands"][0], "FAIL")

    def test_fails_on_missing_locked_collection(self) -> None:
        snapshot, lock, guides = _make_parity_fixtures()
        snapshot["collections"] = [{"handle": "dog-beds"}]
        checks = audit_catalog.evaluate_store_parity(snapshot, lock, guides)
        by_name = {name: (st, det) for st, name, det in checks}
        self.assertEqual(by_name["Collections Parity"][0], "FAIL")
        self.assertIn("toys", by_name["Collections Parity"][1])

    def test_fails_on_missing_guide_product_handle(self) -> None:
        snapshot, lock, guides = _make_parity_fixtures()
        guides_mut = copy.deepcopy(guides)
        guides_mut[0]["featured_product_handles"].append("ghost-product")
        guides_mut[0]["body_html"] += ' <a href="/products/missing-in-body">Missing</a>'
        checks = audit_catalog.evaluate_store_parity(snapshot, lock, guides_mut)
        by_name = {name: (st, det) for st, name, det in checks}
        self.assertEqual(by_name["Buying Guides Product Handle Parity"][0], "FAIL")
        self.assertIn("ghost-product", by_name["Buying Guides Product Handle Parity"][1])
        self.assertIn("missing-in-body", by_name["Buying Guides Product Handle Parity"][1])

    def test_fails_on_missing_locked_article_in_live_sitemap(self) -> None:
        snapshot, lock, guides = _make_parity_fixtures()
        snapshot["blog_urls"] = [
            "https://petssupplyusa.myshopify.com/blogs/pet-guides",
            "https://petssupplyusa.myshopify.com/blogs/pet-guides/guide-one",
        ]
        checks = audit_catalog.evaluate_store_parity(snapshot, lock, guides)
        by_name = {name: (st, det) for st, name, det in checks}
        self.assertEqual(by_name["Buying Guides Live Article Parity"][0], "FAIL")
        self.assertIn("guide-two", by_name["Buying Guides Live Article Parity"][1])

    def test_fetch_public_catalog_parses_article_sitemap(self) -> None:
        sitemap_index = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://example.myshopify.com/sitemap_blogs_1.xml</loc></sitemap>
  <sitemap><loc>https://example.myshopify.com/sitemap_articles_1.xml</loc></sitemap>
</sitemapindex>"""
        blogs_xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.myshopify.com/blogs/pet-guides</loc></url>
</urlset>"""
        articles_xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.myshopify.com/blogs/pet-guides/guide-one</loc></url>
  <url><loc>https://example.myshopify.com/blogs/pet-guides/guide-two</loc></url>
</urlset>"""

        def fake_get(url: str, timeout: int = 20) -> tuple[int, str, str]:
            if "/products.json" in url:
                return 200, url, json.dumps({"products": [{"handle": "prod-a", "vendor": "Vendor Alpha"}]})
            if "/collections.json" in url:
                return 200, url, json.dumps({"collections": [{"handle": "dog-beds"}]})
            if url.endswith("/sitemap.xml"):
                return 200, url, sitemap_index
            if "sitemap_blogs_1.xml" in url:
                return 200, url, blogs_xml
            if "sitemap_articles_1.xml" in url:
                return 200, url, articles_xml
            return 404, url, ""

        with mock.patch.object(audit_catalog, "http_get_text", side_effect=fake_get):
            snap = audit_catalog.fetch_public_catalog("example.myshopify.com")

        self.assertEqual(
            snap["blog_urls"],
            [
                "https://example.myshopify.com/blogs/pet-guides",
                "https://example.myshopify.com/blogs/pet-guides/guide-one",
                "https://example.myshopify.com/blogs/pet-guides/guide-two",
            ],
        )
        self.assertEqual(snap["blog_url_count"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
