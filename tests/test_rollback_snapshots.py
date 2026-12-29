#!/usr/bin/env python3
"""
Offline tests for pre-mutation rollback snapshots and single-command rollback
in scripts/shopify_setup.py and scripts/migrate_buying_guides.py.
Uses an in-memory fake Shopify Admin GraphQL state (no live network calls).
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import migrate_buying_guides  # noqa: E402
import shopify_setup  # noqa: E402


class FakeShopifyAdmin:
    """In-memory fake Shopify Admin GraphQL backend for deterministic rollback tests."""

    def __init__(self) -> None:
        self.next_id = 100
        self.metafield_definitions: list[dict[str, Any]] = []
        self.pages: list[dict[str, Any]] = []
        self.blogs: list[dict[str, Any]] = []
        self.articles: list[dict[str, Any]] = []
        self.redirects: list[dict[str, Any]] = []
        self.products: dict[str, str] = {"west-paw-toppl": "gid://shopify/Product/1"}
        self.mutation_log: list[str] = []

    def _gid(self, kind: str) -> str:
        self.next_id += 1
        return f"gid://shopify/{kind}/{self.next_id}"

    def snapshot_state(self) -> dict[str, Any]:
        return copy.deepcopy(
            {
                "metafield_definitions": self.metafield_definitions,
                "pages": self.pages,
                "blogs": self.blogs,
                "articles": self.articles,
                "redirects": self.redirects,
            }
        )

    def handle(self, gql: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        v = variables or {}
        if "metafieldDefinitions(" in gql:
            nodes = [
                d
                for d in self.metafield_definitions
                if d["ownerType"] == v["ownerType"]
                and d["namespace"] == v["namespace"]
                and d["key"] == v["key"]
            ]
            return {"metafieldDefinitions": {"nodes": copy.deepcopy(nodes[:1])}}

        if "metafieldDefinitionCreate(" in gql:
            self.mutation_log.append("metafieldDefinitionCreate")
            defn = v["definition"]
            rec = {
                "id": self._gid("MetafieldDefinition"),
                "ownerType": defn["ownerType"],
                "namespace": defn["namespace"],
                "key": defn["key"],
                "name": defn["name"],
                "type": {"name": defn["type"]},
                "pinnedPosition": 1 if defn.get("pin") else None,
                "access": {"storefront": (defn.get("access") or {}).get("storefront", "NONE")},
            }
            self.metafield_definitions.append(rec)
            return {"metafieldDefinitionCreate": {"createdDefinition": copy.deepcopy(rec), "userErrors": []}}

        if "metafieldDefinitionDelete(" in gql:
            self.mutation_log.append("metafieldDefinitionDelete")
            target_id = v["id"]
            self.metafield_definitions = [d for d in self.metafield_definitions if d["id"] != target_id]
            return {"metafieldDefinitionDelete": {"deletedDefinitionId": target_id, "userErrors": []}}

        if "pages(" in gql:
            return {"pages": {"nodes": copy.deepcopy(self.pages)}}

        if "pageCreate(" in gql:
            self.mutation_log.append("pageCreate")
            p = v["page"]
            rec = {
                "id": self._gid("Page"),
                "title": p["title"],
                "handle": p["handle"],
                "body": p.get("body", ""),
                "templateSuffix": p.get("templateSuffix", ""),
                "isPublished": bool(p.get("isPublished")),
            }
            self.pages.append(rec)
            return {"pageCreate": {"page": copy.deepcopy(rec), "userErrors": []}}

        if "pageUpdate(" in gql:
            self.mutation_log.append("pageUpdate")
            p = v["page"]
            for rec in self.pages:
                if rec["id"] == v["id"]:
                    rec.update(p)
                    return {"pageUpdate": {"page": copy.deepcopy(rec), "userErrors": []}}
            return {"pageUpdate": {"page": None, "userErrors": [{"field": "id", "message": "Not found"}]}}

        if "pageDelete(" in gql:
            self.mutation_log.append("pageDelete")
            target_id = v["id"]
            self.pages = [p for p in self.pages if p["id"] != target_id]
            return {"pageDelete": {"deletedPageId": target_id, "userErrors": []}}

        if "blogs(" in gql:
            return {"blogs": {"nodes": copy.deepcopy(self.blogs)}}

        if "blogCreate(" in gql:
            self.mutation_log.append("blogCreate")
            b = v["blog"]
            rec = {"id": self._gid("Blog"), "handle": b["handle"], "title": b["title"]}
            self.blogs.append(rec)
            return {"blogCreate": {"blog": copy.deepcopy(rec), "userErrors": []}}

        if "blogDelete(" in gql:
            self.mutation_log.append("blogDelete")
            target_id = v["id"]
            self.blogs = [b for b in self.blogs if b["id"] != target_id]
            return {"blogDelete": {"deletedBlogId": target_id, "userErrors": []}}

        if "productByHandle(" in gql:
            h = v["handle"]
            pid = self.products.get(h)
            return {"productByHandle": {"id": pid, "handle": h} if pid else None}

        if "articles(" in gql:
            q_val = v.get("query", "")
            handle = q_val.split("handle:", 1)[1] if "handle:" in q_val else ""
            nodes = [a for a in self.articles if not handle or a["handle"] == handle]
            return {"articles": {"nodes": copy.deepcopy(nodes)}}

        if "articleCreate(" in gql:
            self.mutation_log.append("articleCreate")
            a = v["article"]
            blog = next((b for b in self.blogs if b["id"] == a["blogId"]), {"id": a["blogId"], "handle": "pet-guides"})
            rec = {
                "id": self._gid("Article"),
                "handle": a["handle"],
                "title": a["title"],
                "body": a["body"],
                "summary": a["summary"],
                "isPublished": bool(a["isPublished"]),
                "blog": {"id": blog["id"], "handle": blog["handle"]},
                "metafields": {"nodes": []},
            }
            self.articles.append(rec)
            return {"articleCreate": {"article": copy.deepcopy(rec), "userErrors": []}}

        if "articleUpdate(" in gql:
            self.mutation_log.append("articleUpdate")
            a = v["article"]
            for rec in self.articles:
                if rec["id"] == v["id"]:
                    for key in ("title", "body", "summary", "isPublished"):
                        if key in a:
                            rec[key] = a[key]
                    return {"articleUpdate": {"article": copy.deepcopy(rec), "userErrors": []}}
            return {"articleUpdate": {"article": None, "userErrors": [{"field": "id", "message": "Not found"}]}}

        if "articleDelete(" in gql:
            self.mutation_log.append("articleDelete")
            target_id = v["id"]
            self.articles = [a for a in self.articles if a["id"] != target_id]
            return {"articleDelete": {"deletedArticleId": target_id, "userErrors": []}}

        if "metafieldsSet(" in gql:
            self.mutation_log.append("metafieldsSet")
            for mf in v["metafields"]:
                for rec in self.articles:
                    if rec["id"] == mf["ownerId"]:
                        nodes = rec["metafields"]["nodes"]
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
                for rec in self.articles:
                    if rec["id"] == mf["ownerId"]:
                        before = rec["metafields"]["nodes"]
                        rec["metafields"]["nodes"] = [
                            n for n in before if not (n["namespace"] == mf["namespace"] and n["key"] == mf["key"])
                        ]
                        deleted.append(mf)
            return {"metafieldsDelete": {"deletedMetafields": deleted, "userErrors": []}}

        if "urlRedirects(" in gql:
            q_val = v.get("query", "")
            path = q_val.split("path:", 1)[1] if "path:" in q_val else ""
            nodes = [r for r in self.redirects if not path or r["path"] == path]
            return {"urlRedirects": {"nodes": copy.deepcopy(nodes)}}

        if "urlRedirectCreate(" in gql:
            self.mutation_log.append("urlRedirectCreate")
            ur = v["urlRedirect"]
            if any(r["path"] == ur["path"] for r in self.redirects):
                return {"urlRedirectCreate": {"urlRedirect": None, "userErrors": [{"field": "path", "message": "Path already taken"}]}}
            rec = {"id": self._gid("UrlRedirect"), "path": ur["path"], "target": ur["target"]}
            self.redirects.append(rec)
            return {"urlRedirectCreate": {"urlRedirect": copy.deepcopy(rec), "userErrors": []}}

        if "urlRedirectDelete(" in gql:
            self.mutation_log.append("urlRedirectDelete")
            target_id = v["id"]
            self.redirects = [r for r in self.redirects if r["id"] != target_id]
            return {"urlRedirectDelete": {"deletedUrlRedirectId": target_id, "userErrors": []}}

        raise AssertionError(f"Unhandled GraphQL query in test double: {gql[:120]}")


class TestShopifySetupRollback(unittest.TestCase):
    def test_apply_and_rollback_restores_exact_state(self) -> None:
        fake = FakeShopifyAdmin()
        fake.metafield_definitions.append(
            {
                "id": "gid://shopify/MetafieldDefinition/1",
                "ownerType": "PRODUCT",
                "namespace": "pet_supply",
                "key": "best_for",
                "name": "Best For",
                "type": {"name": "single_line_text_field"},
                "pinnedPosition": 1,
                "access": {"storefront": "PUBLIC_READ"},
            }
        )
        fake.pages.append(
            {
                "id": "gid://shopify/Page/10",
                "title": "Accessibility Statement",
                "handle": "accessibility",
                "body": "<p>Old</p>",
                "templateSuffix": "legacy",
                "isPublished": False,
            }
        )
        initial_state = fake.snapshot_state()

        client = mock.Mock()
        client.shop = "petssupplyusa.myshopify.com"
        client.api_version = "2025-01"
        client.query.side_effect = fake.handle

        with tempfile.TemporaryDirectory() as tmp:
            snap = shopify_setup.capture_pre_mutation_snapshot(client)
            snap_path = shopify_setup.save_snapshot(snap, Path(tmp))
            self.assertTrue(snap_path.exists())
            self.assertEqual(fake.mutation_log, [])  # Zero mutations during snapshot

            for defn in shopify_setup.PRODUCT_METAFIELDS + shopify_setup.ARTICLE_METAFIELDS:
                shopify_setup.ensure_metafield_definition(client, defn, apply_changes=True)
            shopify_setup.ensure_accessibility_page(client, apply_changes=True)

            self.assertEqual(len(fake.metafield_definitions), 6)
            self.assertEqual(fake.pages[0]["templateSuffix"], "accessibility")
            self.assertTrue(fake.pages[0]["isPublished"])

            rc = shopify_setup.rollback_from_snapshot(client, snap_path)
            self.assertEqual(rc, 0)
            self.assertEqual(fake.snapshot_state(), initial_state)

    def test_rollback_rejects_missing_or_invalid_snapshot(self) -> None:
        client = mock.Mock()
        client.shop = "petssupplyusa.myshopify.com"
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.json"
            self.assertEqual(shopify_setup.rollback_from_snapshot(client, missing), 1)

            bad = Path(tmp) / "bad.json"
            bad.write_text('{"script": "other"}', encoding="utf-8")
            self.assertEqual(shopify_setup.rollback_from_snapshot(client, bad), 1)


class TestMigrateBuyingGuidesRollback(unittest.TestCase):
    def test_apply_and_rollback_restores_exact_state(self) -> None:
        fake = FakeShopifyAdmin()
        fake.blogs.append({"id": "gid://shopify/Blog/1", "handle": "pet-guides", "title": "Buying Guides"})
        fake.articles.append(
            {
                "id": "gid://shopify/Article/50",
                "handle": "guide-one",
                "title": "Old Title",
                "body": "<p>Old body</p>",
                "summary": "Old summary",
                "isPublished": False,
                "blog": {"id": "gid://shopify/Blog/1", "handle": "pet-guides"},
                "metafields": {
                    "nodes": [
                        {
                            "id": "gid://shopify/Metafield/70",
                            "namespace": "guides",
                            "key": "quick_verdict",
                            "type": "multi_line_text_field",
                            "value": "Old verdict",
                        }
                    ]
                },
            }
        )
        fake.redirects.append(
            {"id": "gid://shopify/UrlRedirect/80", "path": "/old-existing", "target": "/blogs/pet-guides/guide-one"}
        )
        initial_state = fake.snapshot_state()

        guides = [
            {
                "handle": "guide-one",
                "title": "New Title 1",
                "body_html": "<p>New body 1</p>",
                "summary": "New summary 1",
                "quick_verdict": "New verdict 1",
                "faq": [{"question": "Q1", "answer": "A1"}],
                "featured_product_handles": ["west-paw-toppl"],
                "legacy_paths": ["/old-existing", "/old-new-1"],
            },
            {
                "handle": "guide-two",
                "title": "New Title 2",
                "body_html": "<p>New body 2</p>",
                "summary": "New summary 2",
                "quick_verdict": "New verdict 2",
                "faq": [{"question": "Q2", "answer": "A2"}],
                "featured_product_handles": [],
                "legacy_paths": ["/old-new-2"],
            },
        ]

        env = {
            "SHOPIFY_SHOP": "petssupplyusa.myshopify.com",
            "SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy",
            "SHOPIFY_API_VERSION": "2025-01",
        }

        def fake_gql(shop: str, token: str, api_version: str, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
            return fake.handle(query, variables)

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(migrate_buying_guides, "gql_call", side_effect=fake_gql):
                rc_apply = migrate_buying_guides.apply_guides(guides, env, snapshot_dir=Path(tmp))
                self.assertEqual(rc_apply, 0)
                snaps = list(Path(tmp).glob("migrate_buying_guides_*.json"))
                self.assertEqual(len(snaps), 1)
                self.assertEqual(len(fake.articles), 2)
                self.assertEqual(len(fake.redirects), 3)

                rc_rb = migrate_buying_guides.rollback_from_snapshot(snaps[0], env)
                self.assertEqual(rc_rb, 0)
                self.assertEqual(fake.snapshot_state(), initial_state)

    def test_snapshot_failure_aborts_before_any_mutation(self) -> None:
        fake = FakeShopifyAdmin()
        guides = [
            {
                "handle": "guide-two",
                "title": "New Title 2",
                "body_html": "<p>New body 2</p>",
                "summary": "New summary 2",
                "quick_verdict": "New verdict 2",
                "faq": [{"question": "Q2", "answer": "A2"}],
                "featured_product_handles": [],
                "legacy_paths": [],
            }
        ]
        env = {
            "SHOPIFY_SHOP": "petssupplyusa.myshopify.com",
            "SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy",
            "SHOPIFY_API_VERSION": "2025-01",
        }
        with tempfile.TemporaryDirectory() as tmp:
            with (
                mock.patch.object(migrate_buying_guides, "gql_call", side_effect=lambda s, t, v, q, vars=None: fake.handle(q, vars)),
                mock.patch.object(migrate_buying_guides, "save_snapshot", side_effect=OSError("disk full")),
            ):
                with self.assertRaises(OSError):
                    migrate_buying_guides.apply_guides(guides, env, snapshot_dir=Path(tmp))
                self.assertEqual(fake.mutation_log, [])

    def test_rollback_rejects_missing_or_invalid_snapshot(self) -> None:
        env = {"SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy"}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(migrate_buying_guides.rollback_from_snapshot(Path(tmp) / "missing.json", env), 1)
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"script": "shopify_setup"}', encoding="utf-8")
            self.assertEqual(migrate_buying_guides.rollback_from_snapshot(bad, env), 1)

    def test_select_guides_subset_apply_and_rollback_leaves_other_article_untouched(self) -> None:
        fake = FakeShopifyAdmin()
        fake.blogs.append({"id": "gid://shopify/Blog/1", "handle": "pet-guides", "title": "Buying Guides"})
        fake.articles.extend(
            [
                {
                    "id": "gid://shopify/Article/50",
                    "handle": "guide-one",
                    "title": "Old Title 1",
                    "body": "<p>Old body 1</p>",
                    "summary": "Old summary 1",
                    "isPublished": True,
                    "blog": {"id": "gid://shopify/Blog/1", "handle": "pet-guides"},
                    "metafields": {"nodes": []},
                },
                {
                    "id": "gid://shopify/Article/51",
                    "handle": "guide-two",
                    "title": "Keep Title 2",
                    "body": "<p>Keep body 2</p>",
                    "summary": "Keep summary 2",
                    "isPublished": True,
                    "blog": {"id": "gid://shopify/Blog/1", "handle": "pet-guides"},
                    "metafields": {"nodes": []},
                },
            ]
        )
        initial_state = fake.snapshot_state()
        guide_two_before = copy.deepcopy(fake.articles[1])

        guides = [
            {
                "handle": "guide-one",
                "title": "New Title 1",
                "body_html": "<p>New body 1</p>",
                "summary": "New summary 1",
                "quick_verdict": "New verdict 1",
                "faq": [{"question": "Q1", "answer": "A1"}],
                "featured_product_handles": ["west-paw-toppl"],
                "legacy_paths": [],
            },
            {
                "handle": "guide-two",
                "title": "Should Not Change",
                "body_html": "<p>Should not change</p>",
                "summary": "Should not change",
                "quick_verdict": "Should not change",
                "faq": [{"question": "Q2", "answer": "A2"}],
                "featured_product_handles": [],
                "legacy_paths": [],
            },
        ]
        selected = migrate_buying_guides.select_guides_for_apply(guides, ["guide-one", "guide-one"])
        self.assertEqual([g["handle"] for g in selected], ["guide-one"])

        env = {
            "SHOPIFY_SHOP": "petssupplyusa.myshopify.com",
            "SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy",
            "SHOPIFY_API_VERSION": "2025-01",
        }
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(
                migrate_buying_guides,
                "gql_call",
                side_effect=lambda s, t, v, q, vars=None: fake.handle(q, vars),
            ):
                rc_apply = migrate_buying_guides.apply_guides(selected, env, snapshot_dir=Path(tmp))
                self.assertEqual(rc_apply, 0)
                self.assertEqual(fake.articles[0]["title"], "New Title 1")
                self.assertEqual(fake.articles[1], guide_two_before)

                snaps = list(Path(tmp).glob("migrate_buying_guides_*.json"))
                self.assertEqual(len(snaps), 1)
                snap_data = json.loads(snaps[0].read_text(encoding="utf-8"))
                self.assertEqual([a["handle"] for a in snap_data["articles"]], ["guide-one"])

                rc_rb = migrate_buying_guides.rollback_from_snapshot(snaps[0], env)
                self.assertEqual(rc_rb, 0)
                self.assertEqual(fake.snapshot_state(), initial_state)

    def test_select_guides_rejects_unknown_and_blank_handles(self) -> None:
        guides = [{"handle": "guide-one"}, {"handle": "guide-two"}]
        with self.assertRaisesRegex(ValueError, "Unknown or non-canonical handle\\(s\\): invalid-poison-handle"):
            migrate_buying_guides.select_guides_for_apply(guides, ["guide-one", "invalid-poison-handle"])
        with self.assertRaisesRegex(ValueError, "non-empty handle"):
            migrate_buying_guides.select_guides_for_apply(guides, [])
        with self.assertRaisesRegex(ValueError, "non-empty handle"):
            migrate_buying_guides.select_guides_for_apply(guides, ["   "])

    def test_apply_guides_fails_closed_on_metafields_user_errors(self) -> None:
        fake = FakeShopifyAdmin()
        fake.blogs.append({"id": "gid://shopify/Blog/1", "handle": "pet-guides", "title": "Buying Guides"})
        guides = [
            {
                "handle": "guide-one",
                "title": "New Title 1",
                "body_html": "<p>New body 1</p>",
                "summary": "New summary 1",
                "quick_verdict": "New verdict 1",
                "faq": [{"question": "Q1", "answer": "A1"}],
                "featured_product_handles": [],
                "legacy_paths": [],
            }
        ]
        env = {
            "SHOPIFY_SHOP": "petssupplyusa.myshopify.com",
            "SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy",
            "SHOPIFY_API_VERSION": "2025-01",
        }

        def failing_mf_gql(
            shop: str,
            token: str,
            api_version: str,
            query: str,
            variables: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            if "metafieldsSet(" in query:
                return {"metafieldsSet": {"userErrors": [{"field": "metafields", "message": "Invalid metafield"}]}}
            return fake.handle(query, variables)

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(migrate_buying_guides, "gql_call", side_effect=failing_mf_gql):
                with self.assertRaisesRegex(RuntimeError, "Metafields update failed for guide-one"):
                    migrate_buying_guides.apply_guides(guides, env, snapshot_dir=Path(tmp))

    def test_apply_guides_fails_closed_on_unresolved_featured_product(self) -> None:
        fake = FakeShopifyAdmin()
        fake.blogs.append({"id": "gid://shopify/Blog/1", "handle": "pet-guides", "title": "Buying Guides"})
        guides = [
            {
                "handle": "guide-one",
                "title": "New Title 1",
                "body_html": "<p>New body 1</p>",
                "summary": "New summary 1",
                "quick_verdict": "New verdict 1",
                "faq": [{"question": "Q1", "answer": "A1"}],
                "featured_product_handles": ["missing-product-handle"],
                "legacy_paths": [],
            }
        ]
        env = {
            "SHOPIFY_SHOP": "petssupplyusa.myshopify.com",
            "SHOPIFY_ADMIN_TOKEN": "shpat_test_dummy",
            "SHOPIFY_API_VERSION": "2025-01",
        }
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(
                migrate_buying_guides,
                "gql_call",
                side_effect=lambda s, t, v, q, vars=None: fake.handle(q, vars),
            ):
                with self.assertRaisesRegex(
                    RuntimeError,
                    "Unresolved featured product handle 'missing-product-handle' for guide 'guide-one'",
                ):
                    migrate_buying_guides.apply_guides(guides, env, snapshot_dir=Path(tmp))


if __name__ == "__main__":
    unittest.main(verbosity=2)
