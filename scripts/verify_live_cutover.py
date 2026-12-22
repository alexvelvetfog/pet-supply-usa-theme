#!/usr/bin/env python3
"""
Pet Supply USA — Live Cloudflare Cutover, SEO/GEO, AI-Crawler & Schema Verifier
Python 3 stdlib + PowerShell Resolve-DnsName (Windows) / dig fallback.

Usage:
  python scripts/verify_live_cutover.py --report docs/LAUNCH_VALIDATION_REPORT.md
  python scripts/verify_live_cutover.py --strict --report docs/LAUNCH_VALIDATION_REPORT.md
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
AI_BOTS = [
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "PerplexityBot",
    "ClaudeBot",
    "Googlebot",
    "Google-Extended",
]
BANNED_OVERLAYS = re.compile(r"\b(accessibe|userway|audioeye|equalweb|acsbapp)\b", re.I)


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def dns_lookup(name: str, rtype: str) -> list[str]:
    if sys.platform == "win32":
        ps = (
            f"Resolve-DnsName -Name '{name}' -Type {rtype} -ErrorAction SilentlyContinue "
            "| Select-Object -ExpandProperty "
            + ("IPAddress" if rtype == "A" else "NameHost" if rtype == "CNAME" else "NameExchange" if rtype == "MX" else "Strings")
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    proc = subprocess.run(["dig", "+short", name, rtype], capture_output=True, text=True, timeout=15)
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


def fetch_no_redirect(url: str, user_agent: str = "Mozilla/5.0 (compatible; PetSupplyUSA-QA/1.0)") -> tuple[int, dict[str, str], str]:
    opener = urllib.request.build_opener(NoRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with opener.open(req, timeout=20) as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, headers, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        headers = {k.lower(): v for k, v in (exc.headers or {}).items()}
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, headers, body
    except Exception as exc:
        return 0, {}, str(exc)


def fetch_follow(url: str, user_agent: str = "Mozilla/5.0 (compatible; PetSupplyUSA-QA/1.0)") -> tuple[int, str, dict[str, str], str]:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp.geturl(), headers, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        headers = {k.lower(): v for k, v in (exc.headers or {}).items()}
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, url, headers, body
    except Exception as exc:
        return 0, url, {}, str(exc)


def extract_json_ld_types(html: str) -> tuple[list[str], list[str]]:
    types: list[str] = []
    errors: list[str] = []
    for raw in re.findall(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(raw.strip())
        except Exception as exc:
            errors.append(f"JSON-LD parse error: {exc}")
            continue
        if isinstance(data, dict):
            if "@graph" in data and isinstance(data["@graph"], list):
                for node in data["@graph"]:
                    if isinstance(node, dict) and node.get("@type"):
                        types.append(str(node["@type"]))
            elif data.get("@type"):
                types.append(str(data["@type"]))
        elif isinstance(data, list):
            for node in data:
                if isinstance(node, dict) and node.get("@type"):
                    types.append(str(node["@type"]))
    return types, errors


def check_html_seo(url: str, expected_canonical: str | None = None, expect_noindex: bool = False) -> tuple[str, str]:
    code, final_url, _, body = fetch_follow(url)
    if code != 200:
        return "WARN", f"HTTP {code} ({final_url})"
    if "/password" in final_url:
        return "WARN", f"Redirected to password gate ({final_url})"
    notes = []
    status = "PASS"
    if BANNED_OVERLAYS.search(body):
        status = "FAIL"
        notes.append("banned accessibility overlay detected")

    m_can = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']', body, re.I)
    canonical = m_can.group(1) if m_can else ""
    if expected_canonical:
        if canonical == expected_canonical:
            notes.append(f"canonical OK ({canonical})")
        else:
            status = "WARN" if status == "PASS" else status
            notes.append(f"canonical='{canonical}' (expected '{expected_canonical}')")
    elif canonical:
        notes.append(f"canonical='{canonical}'")

    has_noindex = bool(re.search(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'][^"\']*noindex[^"\']*["\']', body, re.I))
    if expect_noindex:
        if has_noindex:
            notes.append("noindex,follow OK")
        else:
            status = "WARN" if status == "PASS" else status
            notes.append("missing noindex meta on filtered view")

    ld_types, ld_errs = extract_json_ld_types(body)
    if ld_errs:
        status = "FAIL"
        notes.extend(ld_errs)
    if ld_types.count("FAQPage") > 1:
        status = "FAIL"
        notes.append(f"duplicate FAQPage JSON-LD ({ld_types.count('FAQPage')})")
    notes.append(f"JSON-LD={ld_types or 'none'}")
    return status, "; ".join(notes)


def evaluate_exit_code(counts: dict[str, int], http_zero_count: int, strict: bool) -> int:
    """Return 1 on any FAIL, or in --strict mode on any WARN > 0 or HTTP 0 connection failure."""
    if counts.get("FAIL", 0) > 0:
        return 1
    if strict and (counts.get("WARN", 0) > 0 or http_zero_count > 0):
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify live Cloudflare cutover, AI crawlers, SEO/GEO & schema")
    parser.add_argument("--domain", default="petssupplyusa.com")
    parser.add_argument("--origin", default="petssupplyusa.myshopify.com")
    parser.add_argument("--sample-product-handle", default="")
    parser.add_argument("--report", default=str(ROOT / "docs" / "LAUNCH_VALIDATION_REPORT.md"))
    parser.add_argument("--strict", action="store_true", help="Fail closed: exit 1 on any WARN > 0, FAIL > 0, or HTTP 0 connection failure")
    args = parser.parse_args()

    results: list[tuple[str, str, str, str]] = []  # (section, check, status, detail)
    http_zero_count = 0

    def add(section: str, check: str, status: str, detail: str) -> None:
        nonlocal http_zero_count
        if re.search(r"\bHTTP 0\b", detail):
            http_zero_count += 1
        results.append((section, check, status, detail))
        print(f"  [{status:<4}] {section} | {check}: {detail}")

    print(f"=== Pet Supply USA — Live Cutover & QA Verification ({args.domain}) ===\n")

    # 1. DNS & Email Routing
    a_recs = dns_lookup(args.domain, "A")
    if a_recs == ["23.227.38.65"]:
        add("DNS", f"A {args.domain}", "PASS", f"{a_recs} (Shopify Gray-Cloud OK)")
    elif "23.227.38.65" in a_recs:
        add("DNS", f"A {args.domain}", "WARN", f"Multiple A records found: {a_recs}")
    else:
        add("DNS", f"A {args.domain}", "WARN", f"Got {a_recs or 'none'} (expected 23.227.38.65 DNS-Only)")

    cname_www = dns_lookup(f"www.{args.domain}", "CNAME")
    if any("shops.myshopify.com" in c.lower() for c in cname_www):
        add("DNS", f"CNAME www.{args.domain}", "PASS", str(cname_www))
    else:
        add("DNS", f"CNAME www.{args.domain}", "WARN", f"Got {cname_www or 'none'} (expected shops.myshopify.com)")

    mx_recs = dns_lookup(args.domain, "MX")
    if any("cloudflare.net" in m.lower() for m in mx_recs):
        add("Email", "MX (Cloudflare Email Routing)", "PASS", str(mx_recs))
    else:
        add("Email", "MX (Cloudflare Email Routing)", "WARN", f"Got {mx_recs or 'none'}")

    txt_recs = dns_lookup(args.domain, "TXT")
    if any("spf" in t.lower() for t in txt_recs):
        add("Email", "SPF TXT", "PASS", "; ".join(t for t in txt_recs if "spf" in t.lower()))
    else:
        add("Email", "SPF TXT", "WARN", f"No SPF record found (got {txt_recs or 'none'})")

    dmarc_recs = dns_lookup(f"_dmarc.{args.domain}", "TXT")
    if any("v=dmarc1" in t.lower() for t in dmarc_recs):
        add("Email", "DMARC TXT (_dmarc)", "PASS", "; ".join(dmarc_recs))
    else:
        add("Email", "DMARC TXT (_dmarc)", "WARN", "Missing _dmarc TXT record")

    # 2. Redirects & TLS
    for src in (f"http://{args.domain}/", f"https://www.{args.domain}/", f"https://{args.origin}/"):
        code, headers, _ = fetch_no_redirect(src)
        loc = headers.get("location", "")
        if code in (301, 302, 307, 308) and args.domain in loc and loc.startswith("https://"):
            add("Redirects", src, "PASS", f"HTTP {code} -> {loc}")
        elif code == 200:
            add("Redirects", src, "WARN", "Served HTTP 200 directly instead of 301 to primary https:// domain")
        else:
            add("Redirects", src, "WARN", f"HTTP {code} location='{loc}'")

    # 3. robots.txt & AI Crawlers
    robots_url = f"https://{args.domain}/robots.txt"
    code, _, robots_body = fetch_no_redirect(robots_url)
    if code == 200:
        missing_bots = [b for b in AI_BOTS if b not in robots_body]
        has_sitemap = f"Sitemap: https://{args.domain}/sitemap.xml" in robots_body
        if not missing_bots and has_sitemap:
            add("GEO/Robots", robots_url, "PASS", "All 7 AI crawler rules & canonical Sitemap present")
        else:
            add("GEO/Robots", robots_url, "WARN", f"missing_bots={missing_bots}, has_sitemap={has_sitemap}")
    else:
        add("GEO/Robots", robots_url, "WARN", f"HTTP {code}")

    for bot in AI_BOTS:
        bcode, bheaders, _ = fetch_no_redirect(robots_url, user_agent=f"{bot}/1.0")
        if bcode == 200:
            add("AI WAF", bot, "PASS", "HTTP 200 (not challenged)")
        elif bcode in (403, 429, 503):
            add("AI WAF", bot, "FAIL", f"HTTP {bcode} (cf-mitigated={bheaders.get('cf-mitigated', 'none')})")
        else:
            add("AI WAF", bot, "WARN", f"HTTP {bcode}")

    # 4. /llms.txt
    llms_url = f"https://{args.domain}/llms.txt"
    lcode, lfinal, _, lbody = fetch_follow(llms_url)
    if lcode == 200:
        guides_found = len(re.findall(r"/blogs/pet-guides/[a-z0-9-]+", lbody))
        if guides_found == 18:
            add("GEO/llms.txt", llms_url, "PASS", f"HTTP 200 via {lfinal} (18/18 guides)")
        else:
            add("GEO/llms.txt", llms_url, "WARN", f"HTTP 200 via {lfinal} but found {guides_found}/18 guide links")
    else:
        add("GEO/llms.txt", llms_url, "WARN", f"HTTP {lcode} (not yet published — follow docs/CLOUDFLARE_SHOPIFY_SETUP.md)")

    # 5. Canonical, Noindex & JSON-LD checks on live pages
    sample_handle = args.sample_product_handle
    if not sample_handle:
        snap = ROOT / "data" / "public_store_snapshot.json"
        if snap.exists():
            try:
                prods = json.loads(snap.read_text(encoding="utf-8")).get("products", [])
                if prods:
                    sample_handle = prods[0]["handle"]
            except Exception:
                pass

    page_checks = [
        ("Home", f"https://{args.domain}/", f"https://{args.domain}/", False),
        ("Collection", f"https://{args.domain}/collections/dog-beds", f"https://{args.domain}/collections/dog-beds", False),
        ("Filtered Collection", f"https://{args.domain}/collections/dog-beds?filter.v.availability=1", None, True),
        ("Accessibility Page", f"https://{args.domain}/pages/accessibility", f"https://{args.domain}/pages/accessibility", False),
        ("Buying Guide", f"https://{args.domain}/blogs/pet-guides/best-dog-toys-for-tough-chewers", f"https://{args.domain}/blogs/pet-guides/best-dog-toys-for-tough-chewers", False),
    ]
    if sample_handle:
        page_checks.append(
            (
                "Collection-Scoped PDP Canonical",
                f"https://{args.domain}/collections/dog-beds/products/{sample_handle}?variant=123",
                f"https://{args.domain}/products/{sample_handle}",
                False,
            )
        )

    for label, url, exp_can, exp_ni in page_checks:
        st, det = check_html_seo(url, expected_canonical=exp_can, expect_noindex=exp_ni)
        add("Live SEO", label, st, det)

    # Write report
    counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
    for _, _, st, _ in results:
        counts[st] = counts.get(st, 0) + 1

    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report_lines = [
        "# Pet Supply USA — Launch Validation Report",
        "",
        f"- **Generated:** {now}",
        f"- **Canonical Domain:** `https://{args.domain}`",
        f"- **Origin Store:** `{args.origin}`",
        f"- **Summary:** **{counts['PASS']} PASS**, **{counts['WARN']} WARN**, **{counts['FAIL']} FAIL**",
        "",
        "> This report is generated by `python scripts/verify_live_cutover.py --report docs/LAUNCH_VALIDATION_REPORT.md`.",
        "> Items marked `WARN` indicate pre-cutover or unpublished-theme tasks that must be completed before final sign-off.",
        "",
        "## Live Cutover, DNS, AI Crawler & SEO/GEO Matrix",
        "",
        "| Area | Check | Status | Details |",
        "|---|---|---|---|",
    ]
    for sec, chk, st, det in results:
        safe_det = det.replace("|", "\\|")
        report_lines.append(f"| {sec} | `{chk}` | **{st}** | {safe_det} |")

    report_lines += [
        "",
        "## External Verification Sign-Off Checklist (Manual / Dashboard)",
        "",
        "- [ ] GitHub Actions `Pet Supply USA CI Quality Gate` green on `main`",
        "- [ ] Live `STORE_PREVIEW_URL=https://petssupplyusa.com` set in GitHub repo variables & `wcag-22-aa-playwright-axe` green (0 `critical`/`serious`)",
        "- [ ] Google Rich Results Test passed with 0 errors on Home, Collection, PDP & Buying Guide",
        "- [ ] `https://petssupplyusa.com/sitemap.xml` submitted in Google Search Console & Bing Webmaster Tools",
        "- [ ] Lighthouse / PageSpeed Insights verified (`CLS < 0.05`, `LCP < 2.5s`, Accessibility `100`)",
        "- [ ] Live email routing tested for `support@petssupplyusa.com` and `accessibility@petssupplyusa.com`",
        "- [ ] Manual assistive-tech matrix completed in [`docs/MANUAL_A11Y_SIGN_OFF.md`](MANUAL_A11Y_SIGN_OFF.md)",
        "",
    ]

    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("\n".join(report_lines), encoding="utf-8")
        print(f"Wrote: {report_path}")

    exit_code = evaluate_exit_code(counts, http_zero_count, args.strict)
    print(f"\nSummary: {counts['PASS']} PASS, {counts['WARN']} WARN, {counts['FAIL']} FAIL (HTTP 0: {http_zero_count})")
    if args.strict:
        print(f"Strict mode (--strict): {'FAIL-CLOSED (exit 1)' if exit_code else 'PASS (exit 0)'}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
