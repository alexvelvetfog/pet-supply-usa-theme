#!/usr/bin/env python3
"""Offline unit tests for canonical_base trailing-slash hygiene (prevents https:/ corruption)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_theme  # noqa: E402


SAFE_SNIPPET = (
    "{%- liquid\n"
    "  assign canonical_base = settings.canonical_domain | default: 'https://petssupplyusa.com' | strip\n"
    "  assign canonical_last_char = canonical_base | slice: -1, 1\n"
    "  if canonical_last_char == '/'\n"
    "    assign canonical_len = canonical_base.size | minus: 1\n"
    "    assign canonical_base = canonical_base | slice: 0, canonical_len\n"
    "  endif\n"
    "-%}\n"
)


def _make_clean_tmp_repo(tmp_root: Path) -> None:
    (tmp_root / "snippets").mkdir()
    (tmp_root / "snippets" / "seo-meta.liquid").write_text(SAFE_SNIPPET, encoding="utf-8")
    (tmp_root / "snippets" / "seo-json-ld.liquid").write_text(SAFE_SNIPPET, encoding="utf-8")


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


class TestCanonicalUrlHygiene(unittest.TestCase):
    def test_real_repo_passes_canonical_base_hygiene(self) -> None:
        errors, passed = _run_check(ROOT, validate_theme.check_canonical_base_hygiene)
        self.assertEqual(errors, [])
        self.assertEqual(len(passed), 1)
        self.assertIn("remove_last: '/'", passed[0])

    def test_rejects_remove_last_slash_in_seo_meta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "snippets" / "seo-meta.liquid").write_text(
                "{%- liquid\n"
                "  assign canonical_base = settings.canonical_domain | default: 'https://petssupplyusa.com' | remove_last: '/'\n"
                "-%}\n",
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_canonical_base_hygiene)
            self.assertTrue(
                any("seo-meta.liquid" in e and "remove_last" in e for e in errors),
                f"Expected remove_last failure in seo-meta.liquid, got: {errors}",
            )

    def test_rejects_remove_last_slash_in_seo_json_ld(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            _make_clean_tmp_repo(tmp_root)
            (tmp_root / "snippets" / "seo-json-ld.liquid").write_text(
                "{%- liquid\n"
                "  assign canonical_base = settings.canonical_domain | default: 'https://petssupplyusa.com' | remove_last: '/'\n"
                "-%}\n",
                encoding="utf-8",
            )
            errors, _ = _run_check(tmp_root, validate_theme.check_canonical_base_hygiene)
            self.assertTrue(
                any("seo-json-ld.liquid" in e and "remove_last" in e for e in errors),
                f"Expected remove_last failure in seo-json-ld.liquid, got: {errors}",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
