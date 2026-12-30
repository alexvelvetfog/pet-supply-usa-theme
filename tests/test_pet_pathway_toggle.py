#!/usr/bin/env python3
"""Regression tests for the homepage Dog/Cat pathway toggle ("All Pets", "Shop Dog", "Shop Cat")."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def evaluate_pathway_toggle(css: str, js: str) -> list[str]:
    errors: list[str] = []
    if not re.search(r"(?m)^\s*\[hidden\]\s*\{[^}]*display\s*:\s*none\s*!important", css):
        errors.append("Missing global [hidden] { display: none !important; } rule in assets/base.css")
    if not re.search(r"\.pathway-card\[hidden\]\s*\{[^}]*display\s*:\s*none", css):
        errors.append("Missing .pathway-card[hidden] { display: none; } rule in assets/base.css")
    if not re.search(r"\.pathway-grid--single\s*\{[^}]*grid-template-columns\s*:\s*1fr", css):
        errors.append("Missing .pathway-grid--single single-column layout rule in assets/base.css")

    required_js = (
        ("data-pet-toggle", "pathway button selector"),
        ("data-pet-card", "pathway card selector"),
        ("card.hidden = !show", "card visibility toggle"),
        ("pathway-grid--single", "single-card grid class toggle"),
        ("document.readyState", "readyState initialization guard"),
        ("shopify:section:load", "Theme Editor section reload listener"),
    )
    for token, label in required_js:
        if token not in js:
            errors.append(f"Missing {label} ({token!r}) in assets/accessibility.js")
    return errors


class TestPetPathwayToggle(unittest.TestCase):
    def test_real_repo_pathway_toggle_is_valid(self) -> None:
        css = (ROOT / "assets" / "base.css").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "accessibility.js").read_text(encoding="utf-8")
        self.assertEqual(evaluate_pathway_toggle(css, js), [])

    def test_poison_pill_detects_missing_hidden_override(self) -> None:
        css = (ROOT / "assets" / "base.css").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "accessibility.js").read_text(encoding="utf-8")
        broken_css = re.sub(r"\.pathway-card\[hidden\]\s*\{[^}]*\}", "", css)
        errors = evaluate_pathway_toggle(broken_css, js)
        self.assertTrue(any(".pathway-card[hidden]" in e for e in errors), f"Expected hidden rule failure, got: {errors}")

    def test_poison_pill_detects_missing_global_hidden_and_section_reload(self) -> None:
        css = (ROOT / "assets" / "base.css").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "accessibility.js").read_text(encoding="utf-8")
        broken_css = re.sub(r"(?m)^\s*\[hidden\]\s*\{[^}]*\}", "", css)
        broken_js = js.replace("shopify:section:load", "removed:event")
        errors = evaluate_pathway_toggle(broken_css, broken_js)
        self.assertTrue(any("[hidden]" in e for e in errors), f"Expected global [hidden] failure, got: {errors}")
        self.assertTrue(any("shopify:section:load" in e for e in errors), f"Expected section reload failure, got: {errors}")


if __name__ == "__main__":
    unittest.main()
