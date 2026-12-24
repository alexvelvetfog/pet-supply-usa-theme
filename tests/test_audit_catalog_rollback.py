#!/usr/bin/env python3
"""
Offline tests for pre-mutation rollback snapshots, single-command --rollback,
and unverified trusted_brands gating in scripts/audit_catalog.py.
Uses an in-memory fake Shopify Admin GraphQL state (no live network calls).
"""
from __future__ import annotations

import copy
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import audit_catalog  # noqa: E402


class FakeCatalogShopifyAdmin:
    """In-memory fake Shopify Admin GraphQL backend for product backfill/rollback tests."""

    def __init__(self) -> None:
        self.next_id = 100
        self.products: list[dict[str, Any]] = []
        self.mutation_log: list[str] = []

    def _gid(self, kind: str) -> str:
        self.next_id += 1
        return f"gid://shopify/{kind}/{self.next_id}"

    def snapshot_state(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self.products)

    def handle(self, gql: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        v = variables or {}
        if "productByHandle(" in gql:
            h = v["handle"]
            prod = next((p for p in self.products if p["handle"] == h), None)
            return {"productByHandle": copy.deepcopy(prod)}

        if "metafieldsSet(" in gql:
            self.mutation_log.append("metafieldsSet")
            for mf in v["metafields"]:
                for prod in self.products:
                    if prod["id"] == mf["ownerId"]:
                        nodes = prod["metafields"]["nodes"]
                        existing = next(
                            (n for n in nodes if n["namespace"] == mf["namespace"] and n["key"] == mf["key"]),
                            None,
                        )
                        if existing:
                            existing["type"] = mf["type"]
                            existing["value"] = mf["value"]
                        else:
                            nodes.append(
                                {
                                    "id": self._gid("Metafield"),
                                    "namespace": mf["namespace"],
                                    "key": mf["key"],
                                    "type": mf["type"],
                                    "value": mf["value"],
                                }
                            )
            return {"metafieldsSet": {"userErrors": []}}

        if "metafieldsDelete(" in gql:
            self.mutation_log.append("metafieldsDelete")
            deleted = []
            for mf in v["metafields"]:
                for prod in self.products:
                    if prod["id"] == mf["ownerId"]:
                        before = prod["metafields"]["nodes"]
                        prod["metafields"]["nodes"] = [
                            n for n in before if not (n["namespace"] == mf["namespace"] and n["key"] == mf["key"])
                        ]
                        deleted.append(mf)
            return {"metafieldsDelete": {"deletedMetafields": deleted, "userErrors": []}}

        if "tagsAdd(" in gql:
            self.mutation_log.append("tagsAdd")
            for prod in self.products:
                if prod["id"] == v["id"]:
                    for tag in v["tags"]:
                        if tag not in prod["tags"]:
                            prod["tags"].append(tag)
            return {"tagsAdd": {"userErrors": []}}

        if "tagsRemove(" in gql:
            self.mutation_log.append("tagsRemove")
            for prod in self.products:
                if prod["id"] == v["id"]:
                    prod["tags"] = [t for t in prod["tags"] if t not in v["tags"]]
            return {"tagsRemove": {"userErrors": []}}

        raise AssertionError(f"Unhandled GraphQL query in test double: {gql[:120]}")


def _write_verified_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=audit_catalog.BACKFILL_FIELDNAMES)
        writer.writeheader()
        for r in rows:
            full = {k: "" for k in audit_catalog.BACKFILL_FIELDNAMES}
            full.update(r)
            writer.writerow(full)


class TestAuditCatalogRollback(unittest.TestCase):
    def test_backfill_apply_and_rollback_restores_exact_state(self) -> None:
        fake = FakeCatalogShopifyAdmin()
        fake.products.extend(
            [
                {
                    "id": "gid://shopify/Product/1",
                    "handle": "west-paw-toppl",
                    "tags": ["Dog", "Puzzle"],
                    "media": {"nodes": []},
                    "metafields": {
                        "nodes": [
                            {
                                "id": "gid://shopify/Metafield/10",
                                "namespace": "pet_supply",
                                "key": "best_for",
                                "type": "single_line_text_field",
                                "value": "Old Best For",
                            }
                        ]
                    },
                },
                {
                    "id": "gid://shopify/Product/2",
                    "handle": "farm-to-pet-turkey",
                    "tags": ["USA Sourced", "Treats"],
                    "media": {"nodes": []},
                    "metafields": {"nodes": []},
                },
            ]
        )
        initial_state = fake.snapshot_state()

        env = {
            "SHOPIFY_SHOP": "petssupplyusa.myshopify.com",
            "SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy",
            "SHOPIFY_API_VERSION": "2025-01",
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = tmp_path / "verified_backfill.csv"
            snap_dir = tmp_path / "snapshots"
            _write_verified_csv(
                csv_path,
                [
                    {
                        "handle": "west-paw-toppl",
                        "add_usa_sourced_tag": "yes",
                        "best_for": "Moderate to heavy chewers",
                        "materials_ingredients": "Zogoflex recyclable elastomer",
                        "care_washability": "Top-rack dishwasher safe",
                        "review_status": "verified",
                        "verified_source": "Manufacturer spec sheet",
                    },
                    {
                        "handle": "farm-to-pet-turkey",
                        "add_usa_sourced_tag": "yes",
                        "best_for": "All dog sizes",
                        "materials_ingredients": "100% USA turkey breast",
                        "review_status": "verified",
                        "verified_source": "Manufacturer label",
                    },
                ],
            )

            with mock.patch.object(
                audit_catalog,
                "graphql_call",
                side_effect=lambda s, t, v, q, vars=None: fake.handle(q, vars),
            ):
                rc_apply = audit_catalog.run_backfill(csv_path, env, apply_changes=True, snapshot_dir=snap_dir)
                self.assertEqual(rc_apply, 0)

                snaps = list(snap_dir.glob("audit_catalog_*.json"))
                self.assertEqual(len(snaps), 1)
                self.assertIn("USA Sourced", fake.products[0]["tags"])
                self.assertEqual(len(fake.products[0]["metafields"]["nodes"]), 3)
                self.assertEqual(len(fake.products[1]["metafields"]["nodes"]), 2)

                rc_rb = audit_catalog.rollback_from_snapshot(snaps[0], env)
                self.assertEqual(rc_rb, 0)
                self.assertEqual(fake.snapshot_state(), initial_state)

    def test_snapshot_failure_aborts_before_any_mutation(self) -> None:
        fake = FakeCatalogShopifyAdmin()
        fake.products.append(
            {
                "id": "gid://shopify/Product/1",
                "handle": "west-paw-toppl",
                "tags": [],
                "media": {"nodes": []},
                "metafields": {"nodes": []},
            }
        )
        env = {
            "SHOPIFY_SHOP": "petssupplyusa.myshopify.com",
            "SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy",
            "SHOPIFY_API_VERSION": "2025-01",
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = tmp_path / "verified.csv"
            _write_verified_csv(
                csv_path,
                [
                    {
                        "handle": "west-paw-toppl",
                        "best_for": "Heavy chewers",
                        "review_status": "verified",
                        "verified_source": "Manufacturer spec sheet",
                    }
                ],
            )
            with (
                mock.patch.object(
                    audit_catalog,
                    "graphql_call",
                    side_effect=lambda s, t, v, q, vars=None: fake.handle(q, vars),
                ),
                mock.patch.object(audit_catalog, "save_snapshot", side_effect=OSError("disk full")),
            ):
                with self.assertRaises(OSError):
                    audit_catalog.run_backfill(csv_path, env, apply_changes=True, snapshot_dir=tmp_path / "snaps")
                self.assertEqual(fake.mutation_log, [])

    def test_rollback_rejects_missing_or_invalid_snapshot(self) -> None:
        env = {"SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy"}
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            self.assertEqual(audit_catalog.rollback_from_snapshot(tmp_path / "missing.json", env), 1)
            bad = tmp_path / "bad.json"
            bad.write_text('{"script": "shopify_setup"}', encoding="utf-8")
            self.assertEqual(audit_catalog.rollback_from_snapshot(bad, env), 1)
            valid_shape = tmp_path / "valid.json"
            valid_shape.write_text('{"script": "audit_catalog", "products": []}', encoding="utf-8")
            self.assertEqual(audit_catalog.rollback_from_snapshot(valid_shape, {}), 1)

    def test_quarantine_gate_blocks_unverified_before_snapshot(self) -> None:
        env = {"SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy"}
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = tmp_path / "unverified.csv"
            snap_dir = tmp_path / "snaps"
            _write_verified_csv(
                csv_path,
                [
                    {
                        "handle": "west-paw-toppl",
                        "best_for": "Heavy chewers",
                        "review_status": "quarantine_review",
                        "verified_source": "",
                    }
                ],
            )
            with mock.patch.object(audit_catalog, "graphql_call") as mock_gql:
                rc = audit_catalog.run_backfill(csv_path, env, apply_changes=True, snapshot_dir=snap_dir)
                self.assertEqual(rc, 1)
                mock_gql.assert_not_called()
                self.assertFalse(snap_dir.exists())

    def test_trusted_brands_unverified_in_lock_does_not_promote_vendors(self) -> None:
        self.assertIsNone(audit_catalog.load_locked_trusted_brands())
        self.assertFalse(hasattr(audit_catalog, "TRUSTED_VENDORS"))

        snapshot = {
            "shop": "petssupplyusa.myshopify.com",
            "status": "OK",
            "product_count": 1,
            "collection_count": 0,
            "blog_url_count": 0,
            "collections": [],
            "blog_urls": [],
            "products": [
                {
                    "id": 1,
                    "handle": "west-paw-toppl",
                    "title": "West Paw Toppl",
                    "vendor": "West Paw",
                    "product_type": "Toy",
                    "tags": [],
                    "variants": [{"id": 11, "sku": "WP-1", "price": "19.95", "available": True}],
                    "images": [{"id": 21, "alt": "Toppl", "src": "https://example.com/a.jpg"}],
                    "body_excerpt": "Dog toy",
                }
            ],
        }

        # 1. Current repo lock (dynamic_live_shop_vendors)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copy2(ROOT / "CANONICAL_TRUTH.lock.json", tmp_root / "CANONICAL_TRUTH.lock.json")
            with (
                mock.patch.object(audit_catalog, "ROOT", tmp_root),
                mock.patch.object(audit_catalog, "DRAFTS_DIR", tmp_root / "drafts"),
                mock.patch.object(audit_catalog, "QUARANTINE_CSV", tmp_root / "drafts" / "quarantine_catalog_review.csv"),
                mock.patch.object(audit_catalog, "LOCK_PATH", tmp_root / "CANONICAL_TRUTH.lock.json"),
            ):
                audit_catalog.write_audit_outputs(snapshot)
                with (tmp_root / "drafts" / "quarantine_catalog_review.csv").open("r", encoding="utf-8") as fh:
                    rows = list(csv.DictReader(fh))
                self.assertEqual(rows[0]["priority"], "normal")
                report = (tmp_root / "docs" / "CATALOG_AUDIT_REPORT.md").read_text(encoding="utf-8")
                self.assertIn("Dynamic (live shop.vendors)", report)

        # 2. Explicit unverified lock
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            lock_data = json.loads((ROOT / "CANONICAL_TRUTH.lock.json").read_text(encoding="utf-8"))
            lock_data["trusted_brands"] = {
                "status": "unverified_pending_human_confirmation",
                "notes": "Pending human review.",
            }
            (tmp_root / "CANONICAL_TRUTH.lock.json").write_text(json.dumps(lock_data, indent=2), encoding="utf-8")
            with (
                mock.patch.object(audit_catalog, "ROOT", tmp_root),
                mock.patch.object(audit_catalog, "DRAFTS_DIR", tmp_root / "drafts"),
                mock.patch.object(audit_catalog, "QUARANTINE_CSV", tmp_root / "drafts" / "quarantine_catalog_review.csv"),
                mock.patch.object(audit_catalog, "LOCK_PATH", tmp_root / "CANONICAL_TRUTH.lock.json"),
            ):
                audit_catalog.write_audit_outputs(snapshot)
                with (tmp_root / "drafts" / "quarantine_catalog_review.csv").open("r", encoding="utf-8") as fh:
                    rows = list(csv.DictReader(fh))
                self.assertEqual(rows[0]["priority"], "normal")
                report = (tmp_root / "docs" / "CATALOG_AUDIT_REPORT.md").read_text(encoding="utf-8")
                self.assertIn("Unverified (pending human confirmation in CANONICAL_TRUTH.lock.json)", report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
