#!/usr/bin/env python3
"""Regression tests for PDP thumbnail gallery switching and variant image sync."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def evaluate_pdp_gallery(liquid: str, js: str) -> list[str]:
    errors: list[str] = []
    required_liquid = (
        ("data-pdp-main-image", "main PDP image selector"),
        ("data-pdp-thumb", "thumbnail button selector"),
        ("data-media-id=", "media ID attribute for variant sync"),
        ("data-image-src=", "thumbnail fallback src attribute"),
        ("data-image-srcset=", "thumbnail srcset attribute"),
    )
    for token, label in required_liquid:
        if token not in liquid:
            errors.append(f"Missing {label} ({token!r}) in sections/main-product.liquid")

    required_js = (
        ("data-image-srcset", "srcset attribute lookup"),
        ("setAttribute('srcset'", "main image srcset update"),
        ("removeAttribute('srcset'", "main image srcset cleanup"),
        ("featured_media", "variant featured_media sync"),
        ("document.readyState", "readyState initialization guard"),
        ("shopify:section:load", "Theme Editor section reload listener"),
    )
    for token, label in required_js:
        if token not in js:
            errors.append(f"Missing {label} ({token!r}) in assets/product-form.js")
    return errors


class TestPdpGallery(unittest.TestCase):
    def test_real_repo_pdp_gallery_is_valid(self) -> None:
        liquid = (ROOT / "sections" / "main-product.liquid").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "product-form.js").read_text(encoding="utf-8")
        self.assertEqual(evaluate_pdp_gallery(liquid, js), [])

    def test_poison_pill_detects_missing_thumb_srcset_attr(self) -> None:
        liquid = (ROOT / "sections" / "main-product.liquid").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "product-form.js").read_text(encoding="utf-8")
        broken_liquid = liquid.replace("data-image-srcset=", "data-removed-srcset=")
        errors = evaluate_pdp_gallery(broken_liquid, js)
        self.assertTrue(any("data-image-srcset=" in e for e in errors), f"Expected srcset attr failure, got: {errors}")

    def test_poison_pill_detects_missing_js_srcset_update(self) -> None:
        liquid = (ROOT / "sections" / "main-product.liquid").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "product-form.js").read_text(encoding="utf-8")
        broken_js = js.replace("setAttribute('srcset'", "setAttribute('data-noop'")
        errors = evaluate_pdp_gallery(liquid, broken_js)
        self.assertTrue(any("setAttribute('srcset'" in e for e in errors), f"Expected JS srcset update failure, got: {errors}")


if __name__ == "__main__":
    unittest.main()
