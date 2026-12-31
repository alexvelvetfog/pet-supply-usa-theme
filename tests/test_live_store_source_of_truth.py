#!/usr/bin/env python3
"""Offline unit tests for Slice 15A live Shopify store source-of-truth drift gate."""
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
    (tmp_root / "sections").mkdir()
    (tmp_root / "templates").mkdir()
    (tmp_root / "CANONICAL_TRUTH.lock.json").write_text(
        json.dumps(
            {
                "catalog_and_content_architecture": {
                    "canonical_blog_handle": "pet-guides",
                    "canonical_collection_handles": ["frontpage", "dog-beds"],
                    "canonical_article_handles": ["guide-one"],
                }
            }
        ),
        encoding="utf-8",
    )
    (tmp_root / "sections" / "featured-guides.liquid").write_text(
        "{% assign guides_blog = section.settings.blog %}\n"
        "{% if guides_blog == blank %}{% assign guides_blog = blogs['pet-guides'] %}{% endif %}\n"
        "{% for g in guides_blog.articles %}<a href='{{ g.url }}'>{{ g.title }}</a>{% endfor %}\n",
        encoding="utf-8",
    )
    (tmp_root / "sections" / "featured-collection.liquid").write_text(
        "{% assign target_collection = section.settings.collection %}\n"
        "{% if target_collection == blank %}{% assign target_collection = collections['all'] %}{% endif %}\n",
        encoding="utf-8",
    )
    (tmp_root / "templates" / "index.json").write_text(
        json.dumps(
            {
                "sections": {
                    "featured_bestsellers": {
                        "type": "featured-collection",
                        "settings": {"collection": "frontpage"},
                    },
                    "featured_guides": {
                        "type": "featured-guides",
                        "blocks": {},
                        "block_order": [],
                        "settings": {"blog": "pet-guides", "guides_to_show": 4},
                    },
                }
            }
        ),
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


class TestLiveStoreSourceOfTruth(unittest.TestCase):
    def test_real_repo_passes_live_store_source_of_truth(self) -> None:
        errors, passed = _run_check(ROOT, validate_theme.check_live_store_source_of_truth)
        self.assertEqual(errors, [])
        self.assertTrue(any("featured-guides.liquid" in p for p in passed))
        self.assertTrue(any("Zero hardcoded buying guide counts" in p for p in passed))

    def test_rejects_hardcoded_article_url_in_featured_guides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "sections" / "featured-guides.liquid").write_text(
                "{% assign guides_blog = section.settings.blog %}\n"
                "{% for g in guides_blog.articles %}{{ g.url }}{% endfor %}\n"
                '<a href="/blogs/pet-guides/elk-antler-vs-bully-stick">Read</a>\n',
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_live_store_source_of_truth)
            self.assertTrue(
                any("featured-guides.liquid" in e and "elk-antler-vs-bully-stick" in e for e in errors),
                f"Expected hardcoded article URL failure, got: {errors}",
            )

    def test_rejects_non_empty_featured_guides_blocks_in_index_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            idx_path = tmp_root / "templates" / "index.json"
            data = json.loads(idx_path.read_text(encoding="utf-8"))
            data["sections"]["featured_guides"]["blocks"] = {"g1": {"type": "article"}}
            data["sections"]["featured_guides"]["block_order"] = ["g1"]
            idx_path.write_text(json.dumps(data), encoding="utf-8")

            errors, _ = _run_check(tmp_root, validate_theme.check_live_store_source_of_truth)
            self.assertTrue(
                any("featured_guides must have empty blocks and block_order" in e for e in errors),
                f"Expected non-empty blocks failure, got: {errors}",
            )

    def test_rejects_hardcoded_guide_count_in_theme_liquid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "sections" / "footer.liquid").write_text(
                '<a href="/blogs/pet-guides">18 Pet Buying Guides</a>',
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_live_store_source_of_truth)
            self.assertTrue(
                any("sections/footer.liquid" in e and "18 Pet Buying Guides" in e for e in errors),
                f"Expected hardcoded count failure, got: {errors}",
            )

    def test_rejects_dynamic_articles_count_in_theme_liquid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "sections" / "featured-guides.liquid").write_text(
                "{% assign guides_blog = section.settings.blog %}\n"
                "{% if guides_blog == blank %}{% assign guides_blog = blogs['pet-guides'] %}{% endif %}\n"
                "{% for g in guides_blog.articles %}<a href='{{ g.url }}'>{{ g.title }}</a>{% endfor %}\n"
                "Explore All {{ guides_blog.articles_count }} Guides\n",
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_live_store_source_of_truth)
            self.assertTrue(
                any("sections/featured-guides.liquid" in e and "articles_count" in e for e in errors),
                f"Expected dynamic articles_count failure, got: {errors}",
            )

    def test_rejects_hardcoded_guide_count_in_buying_guides_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "data").mkdir()
            (tmp_root / "data" / "buying_guides_18.json").write_text(
                json.dumps([{"handle": "guide-one", "body_html": "<p>complete library of 18 Pet Buying Guides</p>"}]),
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_live_store_source_of_truth)
            self.assertTrue(
                any("data/buying_guides_18.json" in e and "18 Pet Buying Guides" in e for e in errors),
                f"Expected buying_guides_18.json count failure, got: {errors}",
            )

    def test_rejects_hardcoded_guide_count_in_llms_txt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "docs").mkdir()
            (tmp_root / "docs" / "llms.txt").write_text(
                "## Pet Buying Guides (18 Canonical Guides)\n",
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_live_store_source_of_truth)
            self.assertTrue(
                any("docs/llms.txt" in e and "(18 Canonical Guides)" in e for e in errors),
                f"Expected llms.txt count failure, got: {errors}",
            )

    def test_rejects_unset_featured_bestsellers_collection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            idx_path = tmp_root / "templates" / "index.json"
            data = json.loads(idx_path.read_text(encoding="utf-8"))
            del data["sections"]["featured_bestsellers"]["settings"]["collection"]
            idx_path.write_text(json.dumps(data), encoding="utf-8")

            errors, _ = _run_check(tmp_root, validate_theme.check_live_store_source_of_truth)
            self.assertTrue(
                any("featured_bestsellers.settings.collection" in e for e in errors),
                f"Expected unset collection failure, got: {errors}",
            )

    def test_rejects_wrong_blog_setting_in_index_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "data").mkdir()
            (tmp_root / "docs").mkdir()
            (tmp_root / "docs" / "llms.txt").write_text("", encoding="utf-8")
            idx_path = tmp_root / "templates" / "index.json"
            data = json.loads(idx_path.read_text(encoding="utf-8"))
            data["sections"]["featured_guides"]["settings"]["blog"] = "wrong-blog"
            idx_path.write_text(json.dumps(data), encoding="utf-8")

            errors, _ = _run_check(tmp_root, validate_theme.check_blog_grounding)
            self.assertTrue(
                any("templates\\index.json" in e or "templates/index.json" in e for e in errors)
                and any("wrong-blog" in e for e in errors),
                f"Expected blog grounding failure for wrong-blog, got: {errors}",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
