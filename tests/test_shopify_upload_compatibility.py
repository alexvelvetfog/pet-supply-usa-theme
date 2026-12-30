#!/usr/bin/env python3
"""Offline unit tests for Shopify GitHub theme upload compatibility checks."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_theme  # noqa: E402


def _make_clean_tmp_repo(tmp_root: Path) -> None:
    (tmp_root / "config").mkdir()
    (tmp_root / "sections").mkdir()
    (tmp_root / "snippets").mkdir()
    (tmp_root / "config" / "settings_schema.json").write_text(
        json.dumps(
            [
                {
                    "name": "theme_info",
                    "theme_name": "Test Theme",
                    "theme_documentation_url": "https://petssupplyusa.com/pages/accessibility",
                    "theme_support_url": "https://petssupplyusa.com/pages/contact",
                },
                {
                    "name": "General",
                    "settings": [
                        {
                            "type": "text",
                            "id": "brand_name",
                            "label": "Brand Name",
                            "default": "Pet Supply USA",
                        }
                    ],
                },
            ]
        ),
        encoding="utf-8",
    )
    (tmp_root / "sections" / "sample.liquid").write_text(
        "<section>{{ section.settings.heading }}</section>\n"
        "{% schema %}\n"
        '{"name": "Sample", "settings": [{"type": "textarea", "id": "excluded", "label": "Excluded"}]}\n'
        "{% endschema %}\n",
        encoding="utf-8",
    )


def _run_check(tmp_root: Path, fn) -> tuple[list[str], list[str]]:
    orig_root = validate_theme.ROOT
    orig_errors = list(validate_theme.ERRORS)
    orig_passed = list(validate_theme.PASSED)
    try:
        validate_theme.ROOT = tmp_root
        validate_theme.ERRORS.clear()
        validate_theme.PASSED.clear()
        fn()
        return list(validate_theme.ERRORS), list(validate_theme.PASSED)
    finally:
        validate_theme.ROOT = orig_root
        validate_theme.ERRORS[:] = orig_errors
        validate_theme.PASSED[:] = orig_passed


class TestShopifyUploadCompatibility(unittest.TestCase):
    def test_real_repo_passes_shopify_upload_compatibility(self) -> None:
        errors, passed = _run_check(ROOT, validate_theme.check_shopify_upload_compatibility)
        self.assertEqual(errors, [])
        self.assertEqual(len(passed), 3)

    def test_rejects_non_http_theme_support_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            ss_path = tmp_root / "config" / "settings_schema.json"
            data = json.loads(ss_path.read_text(encoding="utf-8"))
            data[0]["theme_support_url"] = "mailto:info.petsupplyusa@gmail.com"
            ss_path.write_text(json.dumps(data), encoding="utf-8")

            errors, _ = _run_check(tmp_root, validate_theme.check_shopify_upload_compatibility)
            self.assertTrue(
                any("theme_support_url" in e and "mailto:" in e for e in errors),
                f"Expected non-HTTP theme_support_url error, got: {errors}",
            )

    def test_rejects_blank_default_in_section_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "sections" / "sample.liquid").write_text(
                "<section>{{ section.settings.excluded }}</section>\n"
                "{% schema %}\n"
                '{"name": "Sample", "settings": [{"type": "textarea", "id": "excluded", "label": "Excluded", "default": ""}]}\n'
                "{% endschema %}\n",
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_shopify_upload_compatibility)
            self.assertTrue(
                any("excluded" in e and "blank default" in e for e in errors),
                f"Expected blank default error in section schema, got: {errors}",
            )

    def test_rejects_blank_default_in_settings_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            ss_path = tmp_root / "config" / "settings_schema.json"
            data = json.loads(ss_path.read_text(encoding="utf-8"))
            data[1]["settings"][0]["default"] = "   "
            ss_path.write_text(json.dumps(data), encoding="utf-8")

            errors, _ = _run_check(tmp_root, validate_theme.check_shopify_upload_compatibility)
            self.assertTrue(
                any("brand_name" in e and "blank default" in e for e in errors),
                f"Expected blank default error in settings_schema.json, got: {errors}",
            )

    def test_rejects_curly_braces_inside_liquid_variable_tag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "snippets" / "bad-json-ld.liquid").write_text(
                '<script type="application/ld+json">\n'
                '"urlTemplate": {{ canonical_base | append: \'/search?q={search_term_string}\' | json }}\n'
                "</script>\n",
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_shopify_upload_compatibility)
            self.assertTrue(
                any("snippets/bad-json-ld.liquid:2" in e for e in errors),
                f"Expected nested braces error at line 2, got: {errors}",
            )

    def test_allows_capture_for_search_url_template(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "snippets" / "good-json-ld.liquid").write_text(
                "{%- capture search_url_template -%}{{ canonical_base }}/search?q={search_term_string}{%- endcapture -%}\n"
                '<script type="application/ld+json">\n'
                '"urlTemplate": {{ search_url_template | json }}\n'
                "</script>\n",
                encoding="utf-8",
            )
            errors, passed = _run_check(tmp_root, validate_theme.check_shopify_upload_compatibility)
            self.assertEqual(errors, [])
            self.assertTrue(any("Zero nested curly braces" in p for p in passed))


if __name__ == "__main__":
    unittest.main(verbosity=2)
