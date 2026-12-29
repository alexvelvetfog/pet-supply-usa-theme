#!/usr/bin/env python3
"""Offline unit tests for Slice 15B Shopify Dev Dashboard client_credentials OAuth auth."""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import migrate_buying_guides  # noqa: E402
import shopify_auth  # noqa: E402
import shopify_setup  # noqa: E402


class _FakeHTTPResponse:
    def __init__(self, body: str) -> None:
        self._body = body.encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeHTTPResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class TestShopifyAuth(unittest.TestCase):
    def test_load_env_reads_dev_dashboard_keys_and_env_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "# comment\n"
                'SHOPIFY_SHOP="petssupplyusa.myshopify.com"\n'
                "SHOPIFY_API_VERSION=2025-01\n"
                "SHOPIFY_CLIENT_ID='cid_from_file'\n"
                "SHOPIFY_CLIENT_SECRET=shpss_from_file\n"
                "SHOPIFY_ADMIN_TOKEN=\n",
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"SHOPIFY_CLIENT_ID": "cid_from_os"}, clear=False):
                loaded = shopify_auth.load_env(env_file)

        self.assertEqual(loaded["SHOPIFY_SHOP"], "petssupplyusa.myshopify.com")
        self.assertEqual(loaded["SHOPIFY_API_VERSION"], "2025-01")
        self.assertEqual(loaded["SHOPIFY_CLIENT_ID"], "cid_from_os")
        self.assertEqual(loaded["SHOPIFY_CLIENT_SECRET"], "shpss_from_file")
        self.assertEqual(loaded["SHOPIFY_ADMIN_TOKEN"], "")

    def test_resolve_admin_token_exchanges_client_credentials(self) -> None:
        captured: dict[str, object] = {}

        def fake_urlopen(req, timeout=30):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["content_type"] = req.get_header("Content-type")
            captured["body"] = req.data.decode("utf-8")
            captured["timeout"] = timeout
            return _FakeHTTPResponse(
                json.dumps(
                    {
                        "access_token": "shpca_live_mock_token",
                        "scope": "read_products,write_products",
                        "expires_in": 86400,
                    }
                )
            )

        env = {
            "SHOPIFY_SHOP": "https://petssupplyusa.myshopify.com/",
            "SHOPIFY_CLIENT_ID": "cid_dummy_123",
            "SHOPIFY_CLIENT_SECRET": "shpss_dummy_secret_456",
            "SHOPIFY_ADMIN_TOKEN": "",
        }
        with mock.patch.object(shopify_auth.urllib.request, "urlopen", side_effect=fake_urlopen):
            token = shopify_auth.resolve_admin_token(env)

        self.assertEqual(token, "shpca_live_mock_token")
        self.assertEqual(captured["url"], "https://petssupplyusa.myshopify.com/admin/oauth/access_token")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["content_type"], "application/x-www-form-urlencoded")
        parsed_body = urllib.parse.parse_qs(str(captured["body"]))
        self.assertEqual(parsed_body["grant_type"], ["client_credentials"])
        self.assertEqual(parsed_body["client_id"], ["cid_dummy_123"])
        self.assertEqual(parsed_body["client_secret"], ["shpss_dummy_secret_456"])

    def test_resolve_admin_token_prefers_valid_static_admin_token_without_network(self) -> None:
        env = {
            "SHOPIFY_ADMIN_TOKEN": "shpat_static_legacy",
            "SHOPIFY_CLIENT_ID": "cid_dummy_123",
            "SHOPIFY_CLIENT_SECRET": "shpss_dummy_secret_456",
        }
        with mock.patch.object(shopify_auth.urllib.request, "urlopen") as mock_open:
            token = shopify_auth.resolve_admin_token(env)

        self.assertEqual(token, "shpat_static_legacy")
        mock_open.assert_not_called()

    def test_rejects_shpss_secret_in_admin_token_without_leaking_secret(self) -> None:
        secret = "shpss_super_secret_value_999"
        with self.assertRaises(RuntimeError) as ctx:
            shopify_auth.resolve_admin_token({"SHOPIFY_ADMIN_TOKEN": secret})
        msg = str(ctx.exception)
        self.assertIn("SHOPIFY_CLIENT_SECRET", msg)
        self.assertIn("SHOPIFY_CLIENT_ID", msg)
        self.assertNotIn(secret, msg)

    def test_rejects_partial_dev_dashboard_credentials(self) -> None:
        with self.assertRaises(RuntimeError) as ctx_id:
            shopify_auth.resolve_admin_token({"SHOPIFY_CLIENT_ID": "cid_only"})
        self.assertIn("SHOPIFY_CLIENT_SECRET", str(ctx_id.exception))

        with self.assertRaises(RuntimeError) as ctx_sec:
            shopify_auth.resolve_admin_token({"SHOPIFY_CLIENT_SECRET": "shpss_only"})
        self.assertIn("SHOPIFY_CLIENT_ID", str(ctx_sec.exception))

    def test_oauth_http_error_fails_closed_and_redacts_secrets(self) -> None:
        cid = "cid_leak_check_111"
        csec = "shpss_leak_check_222"
        other_tok = "shpca_leak_check_333"
        err_body = f"invalid_client for {cid} secret={csec} token={other_tok}".encode("utf-8")
        http_err = urllib.error.HTTPError(
            url="https://petssupplyusa.myshopify.com/admin/oauth/access_token",
            code=401,
            msg="Unauthorized",
            hdrs=None,
            fp=io.BytesIO(err_body),
        )
        with mock.patch.object(shopify_auth.urllib.request, "urlopen", side_effect=http_err):
            with self.assertRaises(RuntimeError) as ctx:
                shopify_auth.exchange_client_credentials("petssupplyusa.myshopify.com", cid, csec)

        msg = str(ctx.exception)
        self.assertIn("HTTP 401", msg)
        self.assertNotIn(cid, msg)
        self.assertNotIn(csec, msg)
        self.assertNotIn(other_tok, msg)
        self.assertIn("[REDACTED]", msg)

    def test_oauth_missing_access_token_or_bad_json_fails_closed(self) -> None:
        with mock.patch.object(
            shopify_auth.urllib.request,
            "urlopen",
            return_value=_FakeHTTPResponse("not-json"),
        ):
            with self.assertRaises(RuntimeError) as ctx_json:
                shopify_auth.exchange_client_credentials("petssupplyusa.myshopify.com", "cid", "shpss_x")
        self.assertIn("invalid JSON", str(ctx_json.exception))

        with mock.patch.object(
            shopify_auth.urllib.request,
            "urlopen",
            return_value=_FakeHTTPResponse(json.dumps({"scope": "read_products"})),
        ):
            with self.assertRaises(RuntimeError) as ctx_tok:
                shopify_auth.exchange_client_credentials("petssupplyusa.myshopify.com", "cid", "shpss_x")
        self.assertIn("missing access_token", str(ctx_tok.exception))

    def test_shopify_setup_and_migrate_use_client_credentials_exchange(self) -> None:
        seen_tokens: list[str] = []

        def fake_setup_query(self, gql, variables=None):
            seen_tokens.append(self.token)
            return {}

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "SHOPIFY_SHOP=petssupplyusa.myshopify.com\n"
                "SHOPIFY_API_VERSION=2025-01\n"
                "SHOPIFY_CLIENT_ID=cid_test\n"
                "SHOPIFY_CLIENT_SECRET=shpss_test_secret\n",
                encoding="utf-8",
            )
            with mock.patch.object(
                shopify_auth,
                "exchange_client_credentials",
                return_value="shpca_exchanged_1",
            ) as mock_exchange, mock.patch.object(
                shopify_setup.ShopifyGraphQLClient,
                "query",
                new=fake_setup_query,
            ), mock.patch.object(
                shopify_setup,
                "audit_collections",
                return_value=["[OK] cols"],
            ), mock.patch.object(
                shopify_setup,
                "audit_promo_shipping_returns",
                return_value=["[OK] policy"],
            ), mock.patch.object(
                sys,
                "argv",
                ["shopify_setup.py", "--dry-run", "--env-file", str(env_file)],
            ):
                rc_setup = shopify_setup.main()

            self.assertEqual(rc_setup, 0)
            mock_exchange.assert_called_once_with("petssupplyusa.myshopify.com", "cid_test", "shpss_test_secret")
            self.assertTrue(seen_tokens and all(t == "shpca_exchanged_1" for t in seen_tokens))

            # Verify migrate_buying_guides.apply_guides also resolves via client_credentials
            snap_dir = Path(tmp) / "snaps"
            env_dict = migrate_buying_guides.load_env(env_file)
            with mock.patch.object(
                shopify_auth,
                "exchange_client_credentials",
                return_value="shpca_exchanged_2",
            ) as mock_exchange_2, mock.patch.object(
                migrate_buying_guides,
                "capture_pre_mutation_snapshot",
                return_value={
                    "schema_version": "1.0.0",
                    "script": "migrate_buying_guides",
                    "created_at": "2026-12-29T00:00:00Z",
                    "shop": "petssupplyusa.myshopify.com",
                    "api_version": "2025-01",
                    "blog": {"existed": True, "id": "gid://shopify/Blog/1", "handle": "pet-guides", "title": "Guides"},
                    "articles": [],
                    "redirects": [],
                },
            ) as mock_snap, mock.patch.object(
                migrate_buying_guides,
                "ensure_blog",
                return_value="gid://shopify/Blog/1",
            ) as mock_blog:
                rc_mig = migrate_buying_guides.apply_guides([], env_dict, snapshot_dir=snap_dir)

            self.assertEqual(rc_mig, 0)
            mock_exchange_2.assert_called_once_with("petssupplyusa.myshopify.com", "cid_test", "shpss_test_secret")
            self.assertEqual(mock_snap.call_args[0][2], "shpca_exchanged_2")
            self.assertEqual(mock_blog.call_args[0][1], "shpca_exchanged_2")


if __name__ == "__main__":
    unittest.main(verbosity=2)
