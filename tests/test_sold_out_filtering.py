#!/usr/bin/env python3
"""Regression tests for sold-out filtering, Out of Stock filter override, and PDP availability sync."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def evaluate_sold_out_handling(
    featured_liquid: str,
    collection_liquid: str,
    guide_liquid: str,
    pdp_liquid: str,
    pdp_js: str,
) -> list[str]:
    errors: list[str] = []

    for token, label in (
        ("unless product.available", "skip sold-out products"),
        ("shown_count", "in-stock display cap counter"),
        ("collections['all']", "live fallback collection"),
    ):
        if token not in featured_liquid:
            errors.append(f"sections/featured-collection.liquid missing {label} ({token!r})")

    for token, label in (
        ("filter.v.availability", "availability filter detection"),
        ("show_out_of_stock", "explicit Out of Stock filter override"),
        ("page_in_stock_count", "in-stock count guard"),
        ("hide_sold_out", "hide_sold_out toggle/flag"),
        ("product.available == false", "sold-out item skip guard"),
        ("displayed_count", "adjusted product count"),
    ):
        if token not in collection_liquid:
            errors.append(f"sections/main-collection-product-grid.liquid missing {label} ({token!r})")

    for token, label in (
        ("available_guide_count", "available guide product count fallback"),
        ("unless prod.available", "skip sold-out guide featured product"),
    ):
        if token not in guide_liquid:
            errors.append(f"sections/guide-product-embed.liquid missing {label} ({token!r})")

    for token, label in (
        ("data-pdp-availability", "dynamic PDP availability badge selector"),
        ("data-unavailable-label", "unavailable variant badge label"),
    ):
        if token not in pdp_liquid:
            errors.append(f"sections/main-product.liquid missing {label} ({token!r})")

    for token, label in (
        ("data-pdp-availability", "PDP availability badge lookup"),
        ("badge--verified", "in-stock badge class toggle"),
        ("badge--soldout", "sold-out badge class toggle"),
        ("updateAvailabilityUI('unavailable')", "unavailable option combination guard"),
    ):
        if token not in pdp_js:
            errors.append(f"assets/product-form.js missing {label} ({token!r})")

    return errors


def _load_real_files() -> tuple[str, str, str, str, str]:
    return (
        (ROOT / "sections" / "featured-collection.liquid").read_text(encoding="utf-8"),
        (ROOT / "sections" / "main-collection-product-grid.liquid").read_text(encoding="utf-8"),
        (ROOT / "sections" / "guide-product-embed.liquid").read_text(encoding="utf-8"),
        (ROOT / "sections" / "main-product.liquid").read_text(encoding="utf-8"),
        (ROOT / "assets" / "product-form.js").read_text(encoding="utf-8"),
    )


class TestSoldOutFiltering(unittest.TestCase):
    def test_real_repo_sold_out_handling_is_valid(self) -> None:
        self.assertEqual(evaluate_sold_out_handling(*_load_real_files()), [])

    def test_poison_pill_detects_unfiltered_featured_collection(self) -> None:
        featured, collection, guide, pdp_liquid, pdp_js = _load_real_files()
        broken_featured = featured.replace("unless product.available", "if product")
        errors = evaluate_sold_out_handling(broken_featured, collection, guide, pdp_liquid, pdp_js)
        self.assertTrue(any("unless product.available" in e for e in errors), f"Expected failure, got: {errors}")

    def test_poison_pill_detects_missing_collection_out_of_stock_filter_override(self) -> None:
        featured, collection, guide, pdp_liquid, pdp_js = _load_real_files()
        broken_collection = collection.replace("filter.v.availability", "filter.v.disabled")
        errors = evaluate_sold_out_handling(featured, broken_collection, guide, pdp_liquid, pdp_js)
        self.assertTrue(any("filter.v.availability" in e for e in errors), f"Expected failure, got: {errors}")

    def test_poison_pill_detects_missing_pdp_availability_badge_sync(self) -> None:
        featured, collection, guide, pdp_liquid, pdp_js = _load_real_files()
        broken_js = pdp_js.replace("badge--soldout", "badge--noop")
        errors = evaluate_sold_out_handling(featured, collection, guide, pdp_liquid, broken_js)
        self.assertTrue(any("badge--soldout" in e for e in errors), f"Expected failure, got: {errors}")

    def test_poison_pill_detects_missing_unavailable_combo_guard(self) -> None:
        featured, collection, guide, pdp_liquid, pdp_js = _load_real_files()
        broken_js = pdp_js.replace("updateAvailabilityUI('unavailable')", "/* removed */")
        errors = evaluate_sold_out_handling(featured, collection, guide, pdp_liquid, broken_js)
        self.assertTrue(any("unavailable" in e for e in errors), f"Expected failure, got: {errors}")


if __name__ == "__main__":
    unittest.main()
