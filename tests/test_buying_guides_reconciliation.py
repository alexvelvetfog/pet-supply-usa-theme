#!/usr/bin/env python3
"""Offline unit tests for Slice 9 buying guide handle reconciliation & lock grounding."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import migrate_buying_guides  # noqa: E402
import validate_theme  # noqa: E402


class TestBuyingGuidesReconciliation(unittest.TestCase):
    def setUp(self) -> None:
        self.lock_path = ROOT / "CANONICAL_TRUTH.lock.json"
        self.llms_path = ROOT / "docs" / "llms.txt"
        self.guides_path = ROOT / "data" / "buying_guides_18.json"
        self.lock = json.loads(self.lock_path.read_text(encoding="utf-8"))
        self.guides = json.loads(self.guides_path.read_text(encoding="utf-8"))

    def test_repo_guides_and_llms_match_canonical_lock(self) -> None:
        errors, warnings = migrate_buying_guides.validate_guides(
            self.guides,
            lock_path=self.lock_path,
            llms_path=self.llms_path,
        )
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

        locked_handles = self.lock["catalog_and_content_architecture"]["canonical_article_handles"]
        self.assertEqual(len(locked_handles), 18)
        self.assertEqual([g["handle"] for g in self.guides], locked_handles)
        for g in self.guides:
            self.assertEqual(g.get("legacy_paths"), [])

    def test_rejects_ungrounded_handle_in_guides(self) -> None:
        mutated = copy.deepcopy(self.guides)
        mutated[0]["handle"] = "best-dog-toys-for-tough-chewers"
        errors, _ = migrate_buying_guides.validate_guides(
            mutated,
            lock_path=self.lock_path,
            llms_path=self.llms_path,
        )
        self.assertTrue(
            any("CANONICAL_TRUTH.lock.json" in e and "best-dog-toys-for-tough-chewers" in e for e in errors),
            f"Expected lock-grounding error for ungrounded handle, got: {errors}",
        )

    def test_rejects_duplicate_and_missing_handles(self) -> None:
        mutated = copy.deepcopy(self.guides)
        mutated[1]["handle"] = mutated[0]["handle"]
        errors, _ = migrate_buying_guides.validate_guides(
            mutated,
            lock_path=self.lock_path,
            llms_path=self.llms_path,
        )
        self.assertTrue(any("Duplicate handles" in e for e in errors), f"Expected duplicate error, got: {errors}")
        self.assertTrue(any("Missing canonical handles" in e for e in errors), f"Expected missing error, got: {errors}")

    def test_rejects_llms_txt_drift_from_lock(self) -> None:
        original_llms = self.llms_path.read_text(encoding="utf-8")
        drifted_llms = original_llms.replace(
            "/blogs/pet-guides/elk-antler-vs-bully-stick",
            "/blogs/pet-guides/best-dog-toys-for-tough-chewers",
            1,
        )
        self.assertNotEqual(original_llms, drifted_llms)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_llms = Path(tmp) / "llms.txt"
            tmp_llms.write_text(drifted_llms, encoding="utf-8")
            errors, _ = migrate_buying_guides.validate_guides(
                self.guides,
                lock_path=self.lock_path,
                llms_path=tmp_llms,
            )
        self.assertTrue(
            any("docs/llms.txt" in e and "CANONICAL_TRUTH.lock.json" in e for e in errors),
            f"Expected llms.txt lock-drift error, got: {errors}",
        )

    def test_rejects_legacy_path_shadowing_canonical_article(self) -> None:
        mutated = copy.deepcopy(self.guides)
        mutated[0]["legacy_paths"] = ["/blogs/pet-guides/elk-antler-vs-bully-stick"]
        errors, _ = migrate_buying_guides.validate_guides(
            mutated,
            lock_path=self.lock_path,
            llms_path=self.llms_path,
        )
        self.assertTrue(
            any("shadows canonical article path" in e for e in errors),
            f"Expected legacy_path shadow error, got: {errors}",
        )

    def test_rejects_placeholder_and_bad_verdict_word_count(self) -> None:
        mutated = copy.deepcopy(self.guides)
        mutated[0]["quick_verdict"] = "Short verdict TBD."
        errors, _ = migrate_buying_guides.validate_guides(
            mutated,
            lock_path=self.lock_path,
            llms_path=self.llms_path,
        )
        self.assertTrue(any("quick_verdict has" in e for e in errors), f"Expected word-count error, got: {errors}")
        self.assertTrue(any("placeholder token" in e for e in errors), f"Expected placeholder error, got: {errors}")

    def test_validate_theme_article_grounding_rejects_ungrounded_reference(self) -> None:
        orig_root = validate_theme.ROOT
        orig_errors = list(validate_theme.ERRORS)
        orig_passed = list(validate_theme.PASSED)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_root = Path(tmp)
                (tmp_root / "sections").mkdir()
                (tmp_root / "data").mkdir()
                (tmp_root / "docs").mkdir()
                (tmp_root / "CANONICAL_TRUTH.lock.json").write_text(
                    json.dumps(
                        {
                            "catalog_and_content_architecture": {
                                "canonical_blog_handle": "pet-guides",
                                "canonical_article_handles": ["elk-antler-vs-bully-stick"],
                            }
                        }
                    ),
                    encoding="utf-8",
                )
                (tmp_root / "sections" / "sample.liquid").write_text(
                    '<a href="/blogs/pet-guides/not-a-real-guide">Broken</a>',
                    encoding="utf-8",
                )
                (tmp_root / "docs" / "llms.txt").write_text(
                    "- [Valid](https://petssupplyusa.com/blogs/pet-guides/elk-antler-vs-bully-stick)\n",
                    encoding="utf-8",
                )
                validate_theme.ROOT = tmp_root
                validate_theme.ERRORS.clear()
                validate_theme.PASSED.clear()
                validate_theme.check_article_grounding()
                self.assertTrue(
                    any("not-a-real-guide" in e for e in validate_theme.ERRORS),
                    f"Expected article grounding failure for not-a-real-guide, got: {validate_theme.ERRORS}",
                )
        finally:
            validate_theme.ROOT = orig_root
            validate_theme.ERRORS[:] = orig_errors
            validate_theme.PASSED[:] = orig_passed


if __name__ == "__main__":
    unittest.main(verbosity=2)
