#!/usr/bin/env python3
"""
Pet Supply USA — Shopify Admin Auth Helper (Python 3 standard library only).

Supports:
  1. Newer Shopify Dev Dashboard apps via OAuth client_credentials grant
     (`SHOPIFY_CLIENT_ID` + `SHOPIFY_CLIENT_SECRET` -> short-lived `shpca_...` token).
  2. Legacy Custom App static Admin API access token (`SHOPIFY_ADMIN_TOKEN=shpat_...`).

Never prints, logs, or leaks credentials or access tokens in exceptions or output.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENV_KEYS = (
    "SHOPIFY_SHOP",
    "SHOPIFY_API_VERSION",
    "SHOPIFY_CLIENT_ID",
    "SHOPIFY_CLIENT_SECRET",
    "SHOPIFY_ADMIN_TOKEN",
)

_TOKEN_PATTERN = re.compile(r"\b(?:shpss|shpat|shpca)_[A-Za-z0-9_-]+\b")


def load_env(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    for key in ENV_KEYS:
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


def _redact_secrets(text: str, *secrets: str) -> str:
    redacted = text or ""
    for secret in secrets:
        if secret:
            redacted = redacted.replace(secret, "[REDACTED]")
    return _TOKEN_PATTERN.sub("[REDACTED]", redacted)


def exchange_client_credentials(
    shop: str,
    client_id: str,
    client_secret: str,
    timeout: int = 30,
) -> str:
    clean_shop = (shop or "").replace("https://", "").replace("http://", "").strip("/")
    if not clean_shop:
        raise RuntimeError("Missing SHOPIFY_SHOP for Dev Dashboard OAuth token exchange.")

    endpoint = f"https://{clean_shop}/admin/oauth/access_token"
    form_body = urllib.parse.urlencode(
        {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=form_body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": "PetSupplyUSA-AdminAuth/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = _redact_secrets(exc.read().decode("utf-8", errors="ignore")[:300], client_id, client_secret)
        raise RuntimeError(f"Shopify OAuth token exchange failed (HTTP {exc.code}): {detail}") from None
    except urllib.error.URLError as exc:
        reason = _redact_secrets(str(exc.reason), client_id, client_secret)
        raise RuntimeError(f"Shopify OAuth token exchange failed (network error): {reason}") from None

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError("Shopify OAuth token exchange returned invalid JSON.") from None

    if not isinstance(payload, dict):
        raise RuntimeError("Shopify OAuth token exchange returned unexpected payload type.")

    token = str(payload.get("access_token") or "").strip()
    if not token:
        raise RuntimeError("Shopify OAuth token exchange response missing access_token.")
    return token


def resolve_admin_token(
    env: dict[str, str],
    default_shop: str = "petssupplyusa.myshopify.com",
) -> str:
    admin_token = (env.get("SHOPIFY_ADMIN_TOKEN") or "").strip()
    client_id = (env.get("SHOPIFY_CLIENT_ID") or "").strip()
    client_secret = (env.get("SHOPIFY_CLIENT_SECRET") or "").strip()

    if admin_token:
        if admin_token.startswith("shpss_"):
            raise RuntimeError(
                "SHOPIFY_ADMIN_TOKEN contains a Client/API Secret (shpss_...). "
                "For Shopify Dev Dashboard apps, move it to SHOPIFY_CLIENT_SECRET "
                "and set SHOPIFY_CLIENT_ID in .env."
            )
        return admin_token

    if client_id and client_secret:
        shop = (env.get("SHOPIFY_SHOP") or "").strip() or default_shop
        return exchange_client_credentials(shop, client_id, client_secret)

    if client_id or client_secret:
        raise RuntimeError(
            "Incomplete Dev Dashboard credentials: set both SHOPIFY_CLIENT_ID "
            "and SHOPIFY_CLIENT_SECRET in .env."
        )

    return ""
