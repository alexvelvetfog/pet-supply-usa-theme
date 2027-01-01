#!/usr/bin/env python3
"""
Pet Supply USA — Static Theme, SEO/GEO, and WCAG 2.2 AA Validator
Uses Python 3 standard library only so it runs anywhere (local sandbox + CI).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERRORS: list[str] = []
PASSED: list[str] = []


def ok(msg: str) -> None:
    PASSED.append(msg)


def fail(msg: str) -> None:
    ERRORS.append(msg)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def relative_luminance(h: str) -> float:
    def channel(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = hex_to_rgb(h)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(c1: str, c2: str) -> float:
    l1 = relative_luminance(c1)
    l2 = relative_luminance(c2)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def check_json_files() -> None:
    json_files = sorted(
        list(ROOT.glob("config/*.json"))
        + list(ROOT.glob("locales/*.json"))
        + list(ROOT.glob("templates/**/*.json"))
        + list(ROOT.glob("sections/*-group.json"))
    )
    count = 0
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
            count += 1
        except Exception as exc:
            fail(f"Invalid JSON in {path.relative_to(ROOT)}: {exc}")
    if count > 0:
        ok(f"All {count} JSON config/locale/template files parsed cleanly")


def check_liquid_schemas_and_refs() -> None:
    sections_dir = ROOT / "sections"
    snippets_dir = ROOT / "snippets"
    available_sections = {p.stem for p in sections_dir.glob("*.liquid")}
    available_snippets = {p.stem for p in snippets_dir.glob("*.liquid")}

    # 1. Verify section schemas parse as JSON
    schema_count = 0
    schema_ok = True
    for p in sorted(sections_dir.glob("*.liquid")):
        txt = p.read_text(encoding="utf-8")
        m = re.search(r"\{%\s*schema\s*%\}(.*?)\{%\s*endschema\s*%\}", txt, re.S)
        if not m:
            fail(f"Missing {{% schema %}} in {p.relative_to(ROOT)}")
            schema_ok = False
            continue
        try:
            json.loads(m.group(1))
            schema_count += 1
        except Exception as exc:
            fail(f"Invalid schema JSON in {p.relative_to(ROOT)}: {exc}")
            schema_ok = False
    if schema_ok:
        ok(f"All {schema_count} section schemas parsed as valid JSON")

    # 2. Verify templates & section groups reference existing sections
    ref_ok = True
    for p in list(ROOT.glob("templates/**/*.json")) + list(ROOT.glob("sections/*-group.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        for sec_id, sec_cfg in data.get("sections", {}).items():
            sec_type = sec_cfg.get("type")
            if sec_type not in available_sections:
                fail(f"{p.relative_to(ROOT)} references missing section type '{sec_type}' ({sec_id})")
                ref_ok = False
    if ref_ok:
        ok("All template and section-group section types resolve to existing files")

    # 3. Verify all {% render 'name' %} references exist (excluding dynamic `render block`)
    missing_snippets = []
    for p in ROOT.rglob("*.liquid"):
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"\{%-?\s*render\s+['\"]([^'\"]+)['\"]", txt):
            name = m.group(1)
            if name not in available_snippets:
                missing_snippets.append(f"{p.relative_to(ROOT)} -> '{name}'")
        if re.search(r"\{%-?\s*include\s+", txt):
            fail(f"Deprecated {{% include %}} found in {p.relative_to(ROOT)}")
    if missing_snippets:
        fail(f"Missing snippets referenced: {', '.join(missing_snippets)}")
    else:
        ok("All {% render %} snippet references exist and zero deprecated {% include %} tags found")


def check_balanced_liquid_tags() -> None:
    pairs = [
        ("if", "endif"),
        ("unless", "endunless"),
        ("for", "endfor"),
        ("case", "endcase"),
        ("capture", "endcapture"),
        ("form", "endform"),
        ("paginate", "endpaginate"),
        ("schema", "endschema"),
        ("comment", "endcomment"),
    ]
    unbalanced = []
    for p in sorted(ROOT.rglob("*.liquid")):
        txt = p.read_text(encoding="utf-8")
        for open_t, close_t in pairs:
            if open_t != "comment":
                scan_txt = re.sub(r"\{%-?\s*comment\s*-?%\}.*?\{%-?\s*endcomment\s*-?%\}", "", txt, flags=re.S)
            else:
                scan_txt = txt
            opens = len(re.findall(rf"\{{%-?\s*{open_t}(?=[\s%-])", scan_txt))
            closes = len(re.findall(rf"\{{%-?\s*{close_t}(?=[\s%-])", scan_txt))
            if opens != closes:
                unbalanced.append(f"{p.relative_to(ROOT)}: {open_t}({opens}) != {close_t}({closes})")
    if unbalanced:
        fail(f"Unbalanced Liquid tags: {'; '.join(unbalanced)}")
    else:
        ok("All Liquid block tags balanced across all .liquid files")


def parse_root_css_vars(css_text: str) -> dict[str, str]:
    m = re.search(r":root\s*\{(.*?)\}", css_text, re.S)
    if not m:
        return {}
    return {
        k.strip(): v.strip()
        for k, v in re.findall(r"--([a-z0-9-]+)\s*:\s*([^;]+);", m.group(1), re.I)
    }


def normalize_hex(val: str) -> str | None:
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", val.strip())
    return f"#{m.group(1).upper()}" if m else None


def check_contrast_tokens() -> None:
    lock_path = ROOT / "CANONICAL_TRUTH.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        locked_palette = lock["wcag_22_aa_palette"]
    except Exception as exc:
        fail(f"Contrast tokens: cannot read wcag_22_aa_palette from CANONICAL_TRUTH.lock.json: {exc}")
        return

    css_vars = parse_root_css_vars((ROOT / "assets/base.css").read_text(encoding="utf-8"))
    settings_current = json.loads((ROOT / "config/settings_data.json").read_text(encoding="utf-8")).get("current", {})

    palette_keys = [k for k, v in locked_palette.items() if k.startswith("color_") and isinstance(v, str)]
    if not palette_keys:
        fail("Contrast tokens: no color_* keys found in CANONICAL_TRUTH.lock.json wcag_22_aa_palette")
        return

    resolved: dict[str, str] = {}
    drift_found = False
    for key in palette_keys:
        lock_hex = normalize_hex(locked_palette[key])
        css_key = key.replace("_", "-")
        css_raw = css_vars.get(css_key, "")
        css_hex = normalize_hex(css_raw) if css_raw else None
        set_raw = str(settings_current.get(key, ""))
        set_hex = normalize_hex(set_raw) if set_raw else None

        if not lock_hex:
            fail(f"Contrast tokens: invalid hex '{locked_palette[key]}' for {key} in CANONICAL_TRUTH.lock.json")
            drift_found = True
            continue
        if css_hex != lock_hex:
            fail(f"assets/base.css --{css_key} ({css_raw or 'missing'}) != CANONICAL_TRUTH.lock.json ({lock_hex})")
            drift_found = True
        if set_hex != lock_hex:
            fail(f"config/settings_data.json current.{key} ({set_raw or 'missing'}) != CANONICAL_TRUTH.lock.json ({lock_hex})")
            drift_found = True
        resolved[key] = css_hex or set_hex or lock_hex

    if not drift_found:
        ok(f"All {len(palette_keys)} palette tokens in assets/base.css and config/settings_data.json match CANONICAL_TRUTH.lock.json")

    pairs = [
        ("color_text_primary", "color_bg_card", 14.0, "Primary text on card white"),
        ("color_text_primary", "color_bg_page", 13.0, "Primary text on page bg"),
        ("color_text_secondary", "color_bg_card", 8.5, "Secondary text on card white"),
        ("color_brand_primary", "color_bg_card", 6.5, "Trust Royal Blue w/ white text"),
        ("color_cta_primary", "color_bg_card", 5.1, "Burnt Orange CTA w/ white text"),
        ("color_cta_hover", "color_bg_card", 7.0, "Burnt Orange hover w/ white text"),
        ("color_accent_badge", "color_bg_card", 4.8, "Verified Green badge w/ white text"),
        ("color_focus_halo_dark", "color_text_primary", 10.0, "Dark-surface focus halo vs navy"),
    ]
    for fg_key, bg_key, floor, label in pairs:
        fg = resolved.get(fg_key)
        bg = resolved.get(bg_key)
        if not fg or not bg:
            fail(f"Contrast check skipped for {label}: missing resolved token ({fg_key}, {bg_key})")
            continue
        ratio = contrast_ratio(fg, bg)
        if ratio < floor:
            fail(f"Contrast too low for {label}: {fg} vs {bg} = {ratio:.2f}:1 (< {floor}:1)")
        else:
            ok(f"Contrast verified: {label} ({ratio:.2f}:1 >= {floor}:1)")


def check_no_overlays() -> None:
    banned = re.compile(r"\b(accessibe|userway|audioeye|equalweb|acsbapp)\b", re.I)
    hits = []
    # Check code files (docs/statement legitimately describe the prohibition)
    for folder in ("layout", "sections", "snippets", "templates", "assets", "config", "tests"):
        base = ROOT / folder
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if p.name == "accessibility-statement.liquid" or p.name == "a11y.spec.ts":
                continue
            if banned.search(txt):
                hits.append(str(p.relative_to(ROOT)))
    if hits:
        fail(f"Forbidden accessibility overlay reference found in: {', '.join(hits)}")
    else:
        ok("Zero third-party accessibility overlay references in theme source")


def check_wcag_guards() -> None:
    theme_liquid = (ROOT / "layout/theme.liquid").read_text(encoding="utf-8")
    css = (ROOT / "assets/base.css").read_text(encoding="utf-8")

    # Viewport lock guard
    if re.search(r"maximum-scale\s*=\s*1|user-scalable\s*=\s*no", theme_liquid, re.I):
        fail("Viewport meta locks zoom!")
    else:
        ok("Viewport meta permits pinch-to-zoom (WCAG 1.4.4)")

    for token, desc in [
        ("skip-to-content-link", "Skip link present in theme.liquid"),
        ('id="MainContent"', "Single #MainContent landmark in theme.liquid"),
        ('id="CartLiveRegion"', "#CartLiveRegion live region in theme.liquid"),
        ("aria-live=\"polite\"", "Polite live region configured"),
    ]:
        if token in theme_liquid:
            ok(desc)
        else:
            fail(f"Missing in layout/theme.liquid: {desc}")

    for token, desc in [
        ("scroll-padding-top", "WCAG 2.4.11 scroll-padding-top in base.css"),
        ("scroll-padding-bottom", "WCAG 2.4.11 scroll-padding-bottom in base.css"),
        ("--target-min: 44px", "WCAG 2.5.8 44px minimum target size token"),
        ("prefers-reduced-motion: reduce", "Reduced motion media query"),
        ("#FACC15", "Dark-surface yellow focus halo"),
        (".accessible-app-wrapper", "Accessible third-party app wrapper CSS overrides"),
    ]:
        if token in css:
            ok(desc)
        else:
            fail(f"Missing in assets/base.css: {desc}")

    # Image alt-text check
    missing_alt = []
    for p in ROOT.rglob("*.liquid"):
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"<img\b[^>]*>", txt, re.S):
            tag = m.group(0)
            if "alt=" not in tag:
                missing_alt.append(f"{p.relative_to(ROOT)}: {tag[:60]}")
    if missing_alt:
        fail(f"<img> missing alt attribute: {'; '.join(missing_alt)}")
    else:
        ok("Every raw <img> element includes an explicit alt attribute")


def check_seo_and_geo() -> None:
    seo_meta = (ROOT / "snippets/seo-meta.liquid").read_text(encoding="utf-8")
    json_ld = (ROOT / "snippets/seo-json-ld.liquid").read_text(encoding="utf-8")
    robots = (ROOT / "templates/robots.txt.liquid").read_text(encoding="utf-8")
    llms = (ROOT / "docs/llms.txt").read_text(encoding="utf-8")
    card = (ROOT / "snippets/card-product.liquid").read_text(encoding="utf-8")

    if "https://petssupplyusa.com" in seo_meta and "/products/" in seo_meta:
        ok("seo-meta.liquid enforces https://petssupplyusa.com canonical & clean /products/ path")
    else:
        fail("seo-meta.liquid missing canonical lock")

    if "within:" in card:
        fail("card-product.liquid uses `within: collection` (duplicate URL hazard)")
    else:
        ok("card-product.liquid outputs clean canonical /products/ URLs without `within:`")

    json_ld_ok = True
    for schema_type in ("Organization", "WebSite", "Product", "hasMerchantReturnPolicy", "shippingDetails", "aggregateRating", "BreadcrumbList", "Article", "FAQPage"):
        if schema_type not in json_ld:
            fail(f"seo-json-ld.liquid missing schema token: {schema_type}")
            json_ld_ok = False
    if json_ld_ok:
        ok("seo-json-ld.liquid includes Organization, WebSite, Product, Return/Shipping, Rating, BreadcrumbList, Article, and FAQPage")

    robots_ok = True
    for bot in ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot", "Googlebot", "Google-Extended"):
        if bot not in robots:
            fail(f"robots.txt.liquid missing AI crawler rule for {bot}")
            robots_ok = False
    if "Sitemap: https://petssupplyusa.com/sitemap.xml" not in robots:
        fail("robots.txt.liquid missing canonical sitemap declaration")
        robots_ok = False
    if robots_ok:
        ok("robots.txt.liquid explicitly allows all 7 AI/search crawlers and declares canonical sitemap")

    lock = json.loads((ROOT / "CANONICAL_TRUTH.lock.json").read_text(encoding="utf-8"))
    arch = lock["catalog_and_content_architecture"]
    blog_handle = arch["canonical_blog_handle"]
    locked_articles = arch["canonical_article_handles"]
    locked_article_set = set(locked_articles)

    guide_handles = re.findall(rf"https://petssupplyusa\.com/blogs/{re.escape(blog_handle)}/([a-z0-9-]+)", llms)
    llms_dupes = sorted({h for h in guide_handles if guide_handles.count(h) > 1})
    llms_errors: list[str] = []
    if len(guide_handles) != len(locked_articles):
        llms_errors.append(f"found {len(guide_handles)} links, expected {len(locked_articles)}")
    if llms_dupes:
        llms_errors.append(f"duplicate handles: {llms_dupes}")
    if set(guide_handles) != locked_article_set:
        missing = sorted(locked_article_set - set(guide_handles))
        extra = sorted(set(guide_handles) - locked_article_set)
        if missing:
            llms_errors.append(f"missing locked handles: {missing}")
        if extra:
            llms_errors.append(f"unexpected handles: {extra}")
    if not llms_errors:
        ok(f"docs/llms.txt contains all {len(locked_articles)} locked canonical Pet Buying Guide URLs with zero duplicates")
    else:
        fail(f"docs/llms.txt buying guides mismatch CANONICAL_TRUTH.lock.json: {'; '.join(llms_errors)}")

    guides_json = ROOT / "data/buying_guides_18.json"
    if not guides_json.exists():
        fail("Missing data/buying_guides_18.json")
    else:
        guides = json.loads(guides_json.read_text(encoding="utf-8"))
        actual_list = [g.get("handle", "") for g in guides]
        actual_handles = set(actual_list)
        guide_dupes = sorted({h for h in actual_list if actual_list.count(h) > 1})
        bad_guides = []
        if len(guides) != len(locked_articles):
            bad_guides.append(f"count {len(guides)} != {len(locked_articles)}")
        if guide_dupes:
            bad_guides.append(f"duplicate handles: {guide_dupes}")
        if actual_handles != locked_article_set:
            missing = sorted(locked_article_set - actual_handles)
            extra = sorted(actual_handles - locked_article_set)
            if missing:
                bad_guides.append(f"missing locked handles: {missing}")
            if extra:
                bad_guides.append(f"unexpected handles: {extra}")
        canonical_paths = {f"/blogs/{blog_handle}/{h}" for h in locked_article_set}
        for g in guides:
            wc = len(re.findall(r"\b[\w'-]+\b", g.get("quick_verdict", "")))
            if wc < 150 or wc > 250:
                bad_guides.append(f"{g.get('handle')}: quick_verdict {wc}w")
            if not (3 <= len(g.get("faq", [])) <= 5):
                bad_guides.append(f"{g.get('handle')}: faq count {len(g.get('faq', []))}")
            for lp in g.get("legacy_paths") or []:
                if lp.rstrip("/") in canonical_paths:
                    bad_guides.append(f"{g.get('handle')}: legacy_path shadows canonical {lp}")
        if bad_guides:
            fail(f"buying_guides_18.json validation failed: {', '.join(bad_guides)}")
        else:
            ok(f"data/buying_guides_18.json matches all {len(locked_articles)} locked canonical handles (150-250w verdicts, 3-5 FAQs, zero legacy collisions)")

    main_article = (ROOT / "sections/main-article.liquid").read_text(encoding="utf-8")
    if "metafield_faqs != blank" in main_article and "elsif faq_blocks.size > 0" in main_article:
        ok("sections/main-article.liquid guards faq-json-ld behind elsif to prevent duplicate FAQPage")
    else:
        fail("sections/main-article.liquid missing metafield FAQ guard against duplicate FAQPage JSON-LD")


def check_collection_grounding() -> None:
    """G-GROUND: every collection handle referenced by theme, data, llms.txt, scripts, or tests
    must be in CANONICAL_TRUTH.lock.json (plus Shopify built-ins `all` and `vendors`).
    Shopify owns collection membership; the lock pins which handles may be linked."""
    lock_path = ROOT / "CANONICAL_TRUTH.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        locked = lock["catalog_and_content_architecture"]["canonical_collection_handles"]
    except Exception as exc:
        fail(f"Collection grounding: cannot read canonical_collection_handles from CANONICAL_TRUTH.lock.json: {exc}")
        return
    if not locked:
        fail("Collection grounding: canonical_collection_handles is empty in CANONICAL_TRUTH.lock.json")
        return
    allowed = set(locked) | {"all", "vendors"}

    scan: list[Path] = []
    for folder in ("layout", "sections", "snippets", "templates", "assets", "config", "locales", "scripts", "tests"):
        base = ROOT / folder
        if base.exists():
            scan += [p for p in base.rglob("*") if p.is_file() and p.suffix in {".liquid", ".json", ".js", ".mjs", ".ts", ".py"}]
    scan += sorted((ROOT / "data").glob("*.json"))
    scan.append(ROOT / "docs/llms.txt")

    url_re = re.compile(r"/collections/([a-z0-9][a-z0-9-]*)")
    liquid_re = re.compile(r"\bcollections\[\s*['\"]([^'\"]+)['\"]\s*\]")

    def json_collection_settings(node, out: list[str]) -> None:
        if isinstance(node, dict):
            for key, val in node.items():
                if isinstance(val, str) and (key == "collection" or key.endswith("_collection")) and val:
                    out.append(val)
                else:
                    json_collection_settings(val, out)
        elif isinstance(node, list):
            for item in node:
                json_collection_settings(item, out)

    bad: list[str] = []
    files_checked = 0
    for p in sorted(set(scan)):
        if not p.exists():
            fail(f"Collection grounding: expected file missing: {p.relative_to(ROOT)}")
            continue
        if p == Path(__file__).resolve():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        files_checked += 1
        handles = url_re.findall(txt) + liquid_re.findall(txt)
        if p.suffix == ".json" and p.parent.name in {"templates", "config", "sections", "customers"}:
            try:
                json_collection_settings(json.loads(txt), handles)
            except Exception:
                pass  # invalid JSON is reported by check_json_files()
        for h in sorted(set(handles)):
            if h not in allowed:
                bad.append(f"{p.relative_to(ROOT)} -> {h}")

    if bad:
        fail(f"Collection handles not in CANONICAL_TRUTH.lock.json: {'; '.join(bad)}")
    else:
        ok(f"All collection references in {files_checked} theme/data/script/test files resolve to the {len(locked)} locked handles (+ all, vendors)")


def check_blog_grounding() -> None:
    """G-GROUND: every blog handle referenced by theme, data, llms.txt, scripts, or tests
    must match canonical_blog_handle in CANONICAL_TRUTH.lock.json."""
    lock_path = ROOT / "CANONICAL_TRUTH.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        locked_blog = lock["catalog_and_content_architecture"]["canonical_blog_handle"]
    except Exception as exc:
        fail(f"Blog grounding: cannot read canonical_blog_handle from CANONICAL_TRUTH.lock.json: {exc}")
        return
    if not locked_blog or not isinstance(locked_blog, str):
        fail("Blog grounding: canonical_blog_handle is empty in CANONICAL_TRUTH.lock.json")
        return

    scan: list[Path] = []
    for folder in ("layout", "sections", "snippets", "templates", "assets", "config", "locales", "scripts", "tests"):
        base = ROOT / folder
        if base.exists():
            scan += [p for p in base.rglob("*") if p.is_file() and p.suffix in {".liquid", ".json", ".js", ".mjs", ".ts", ".py"}]
    scan += sorted((ROOT / "data").glob("*.json"))
    scan.append(ROOT / "docs/llms.txt")

    url_re = re.compile(r"/blogs/([a-z0-9][a-z0-9-]*)")
    liquid_re = re.compile(r"\bblogs\[\s*['\"]([^'\"]+)['\"]\s*\]")

    def json_blog_settings(node, out: list[str]) -> None:
        if isinstance(node, dict):
            for key, val in node.items():
                if isinstance(val, str) and key == "blog" and val:
                    out.append(val)
                else:
                    json_blog_settings(val, out)
        elif isinstance(node, list):
            for item in node:
                json_blog_settings(item, out)

    bad: list[str] = []
    files_checked = 0
    for p in sorted(set(scan)):
        if not p.exists():
            fail(f"Blog grounding: expected file missing: {p.relative_to(ROOT)}")
            continue
        if p == Path(__file__).resolve():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        files_checked += 1
        handles = url_re.findall(txt) + liquid_re.findall(txt)
        if p.suffix == ".json" and p.parent.name in {"templates", "config", "sections", "customers"}:
            try:
                json_blog_settings(json.loads(txt), handles)
            except Exception:
                pass  # invalid JSON is reported by check_json_files()
        for h in sorted(set(handles)):
            if h != locked_blog:
                bad.append(f"{p.relative_to(ROOT)} -> {h}")

    if bad:
        fail(f"Blog handles not matching CANONICAL_TRUTH.lock.json ({locked_blog}): {'; '.join(bad)}")
    else:
        ok(f"All blog references in {files_checked} theme/data/script/test files resolve to locked handle '{locked_blog}'")


def check_article_grounding() -> None:
    """G-GROUND: every /blogs/<locked_blog>/<article_handle> reference in theme, data,
    llms.txt, scripts, and E2E JS/TS tests must resolve to canonical_article_handles in
    CANONICAL_TRUTH.lock.json (excludes tests/*.py so unit tests can inject poison pills)."""
    lock_path = ROOT / "CANONICAL_TRUTH.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        arch = lock["catalog_and_content_architecture"]
        locked_blog = arch["canonical_blog_handle"]
        locked_articles = arch["canonical_article_handles"]
    except Exception as exc:
        fail(f"Article grounding: cannot read canonical_article_handles from CANONICAL_TRUTH.lock.json: {exc}")
        return
    if not locked_blog or not locked_articles:
        fail("Article grounding: canonical_blog_handle or canonical_article_handles is empty in CANONICAL_TRUTH.lock.json")
        return
    allowed = set(locked_articles)

    scan: list[Path] = []
    for folder in ("layout", "sections", "snippets", "templates", "assets", "config", "locales"):
        base = ROOT / folder
        if base.exists():
            scan += [p for p in base.rglob("*") if p.is_file() and p.suffix in {".liquid", ".json", ".js", ".mjs", ".ts"}]
    tests_dir = ROOT / "tests"
    if tests_dir.exists():
        scan += [p for p in tests_dir.rglob("*") if p.is_file() and p.suffix in {".ts", ".mjs", ".js"}]
    scripts_dir = ROOT / "scripts"
    if scripts_dir.exists():
        scan += [p for p in scripts_dir.rglob("*.py") if p.is_file()]
    data_dir = ROOT / "data"
    if data_dir.exists():
        scan += sorted(data_dir.glob("*.json"))
    scan.append(ROOT / "docs/llms.txt")

    url_re = re.compile(rf"/blogs/{re.escape(locked_blog)}/([a-z0-9][a-z0-9-]*)")

    bad: list[str] = []
    files_checked = 0
    for p in sorted(set(scan)):
        if not p.exists():
            fail(f"Article grounding: expected file missing: {p.relative_to(ROOT)}")
            continue
        if p == Path(__file__).resolve():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        files_checked += 1
        for h in sorted(set(url_re.findall(txt))):
            if h not in allowed:
                bad.append(f"{p.relative_to(ROOT)} -> {h}")

    if bad:
        fail(f"Article handles not in CANONICAL_TRUTH.lock.json: {'; '.join(bad)}")
    else:
        ok(f"All /{locked_blog}/ article references in {files_checked} theme/data/script/E2E files resolve to the {len(locked_articles)} locked handles")


def check_liquid_syntax_and_locales() -> None:
    loc = json.loads((ROOT / "locales/en.default.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "config/settings_schema.json").read_text(encoding="utf-8"))
    setting_ids = {s["id"] for grp in schema for s in grp.get("settings", []) if "id" in s}

    def has_key(data: dict, key: str) -> bool:
        cur = data
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return False
        return True

    invalid_liquid_tags = []
    missing_locale_keys = []
    missing_settings = []

    for p in sorted(ROOT.rglob("*.liquid")):
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"\{%-?\s*liquid\b(.*?)-?%\}", txt, re.S):
            if re.search(r"^\s*(capture|endcapture|form|endform|paginate|endpaginate)\b", m.group(1), re.M):
                invalid_liquid_tags.append(str(p.relative_to(ROOT)))
        for m in re.finditer(r"['\"]([a-z0-9_]+(?:\.[a-z0-9_]+)+)['\"]\s*\|\s*t\b", txt):
            if not has_key(loc, m.group(1)):
                missing_locale_keys.append(f"{p.relative_to(ROOT)} -> {m.group(1)}")
        for m in re.finditer(r"(?<!section\.)(?<!block\.)\bsettings\.([a-z0-9_]+)\b", txt):
            if m.group(1) not in setting_ids:
                missing_settings.append(f"{p.relative_to(ROOT)} -> settings.{m.group(1)}")

    if invalid_liquid_tags:
        fail(f"Forbidden block tags inside {{% liquid %}}: {', '.join(invalid_liquid_tags)}")
    else:
        ok("Zero forbidden capture/form/paginate tags inside {% liquid %} blocks")

    if missing_locale_keys:
        fail(f"Missing locale keys in en.default.json: {', '.join(missing_locale_keys)}")
    else:
        ok("All translation keys referenced in Liquid resolve in locales/en.default.json")

    if missing_settings:
        fail(f"Undefined global settings referenced: {', '.join(missing_settings)}")
    else:
        ok("All global settings.<id> references exist in config/settings_schema.json")


def check_required_deliverables() -> None:
    required = [
        ".github/workflows/ci-quality-gate.yml",
        ".theme-check.yml",
        "package.json",
        "playwright.config.ts",
        "tests/a11y.spec.ts",
        "tests/mock-server.mjs",
        "docs/CLOUDFLARE_SHOPIFY_SETUP.md",
        "docs/llms.txt",
        "layout/password.liquid",
        "templates/password.json",
        "templates/gift_card.liquid",
        "templates/customers/account.json",
        "templates/customers/order.json",
        "templates/customers/activate_account.json",
        "templates/customers/reset_password.json",
        "templates/customers/login.json",
        "templates/customers/register.json",
        "templates/customers/addresses.json",
        "templates/page.accessibility.json",
        "sections/accessibility-statement.liquid",
        "sections/trusted-brands.liquid",
        "sections/featured-guides.liquid",
        "snippets/accessible-app-wrapper.liquid",
        "snippets/cart-drawer.liquid",
        "assets/cart-drawer.js",
        "assets/accessibility.js",
        "assets/product-form.js",
    ]
    missing = [r for r in required if not (ROOT / r).exists()]
    if missing:
        fail(f"Missing required files: {', '.join(missing)}")
    else:
        ok(f"All {len(required)} required OS 2.0, CI, QA, accessibility, and documentation deliverables exist")

    ci_yml = (ROOT / ".github/workflows/ci-quality-gate.yml").read_text(encoding="utf-8")
    if not (ROOT / "package-lock.json").exists() and ("npm ci" in ci_yml or "cache: 'npm'" in ci_yml):
        fail("CI workflow uses `npm ci` or `cache: 'npm'` without a committed package-lock.json")
    else:
        ok("CI workflow npm install configuration matches repository lockfile state")

    cf_doc = (ROOT / "docs/CLOUDFLARE_SHOPIFY_SETUP.md").read_text(encoding="utf-8")
    cf_ok = True
    for token in ("23.227.38.65", "shops.myshopify.com", "DNS Only", "info.petsupplyusa@gmail.com", "GPTBot", "PerplexityBot"):
        if token not in cf_doc:
            fail(f"Cloudflare doc missing required token: {token}")
            cf_ok = False
    if cf_ok:
        ok("Cloudflare cutover guide includes exact DNS, gray-cloud, WAF, and Email Routing details")


def check_trusted_brands_grounding() -> None:
    """Fail-closed trusted brands check grounded in CANONICAL_TRUTH.lock.json."""
    lock_path = ROOT / "CANONICAL_TRUTH.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        tb = lock["trusted_brands"]
    except Exception as exc:
        fail(f"Trusted brands grounding: cannot read trusted_brands from CANONICAL_TRUTH.lock.json: {exc}")
        return

    if tb.get("status") != "verified_locked":
        fail(f"trusted_brands.status must be 'verified_locked', got {tb.get('status')!r}")
        return

    strategy = tb.get("strategy")
    if strategy == "dynamic_live_shop_vendors":
        tb_section_path = ROOT / "sections/trusted-brands.liquid"
        if not tb_section_path.exists():
            fail("Missing sections/trusted-brands.liquid")
        else:
            tb_section = tb_section_path.read_text(encoding="utf-8")
            missing_tokens = [tok for tok in ("shop.vendors", "url_for_vendor") if tok not in tb_section]
            if missing_tokens:
                fail(f"sections/trusted-brands.liquid missing dynamic vendor token(s): {', '.join(missing_tokens)}")
            else:
                ok("sections/trusted-brands.liquid renders active brands dynamically via shop.vendors and url_for_vendor")

        if tb.get("hardcoded_brand_highlights_allowed") is False:
            index_path = ROOT / "templates/index.json"
            if not index_path.exists():
                fail("Missing templates/index.json for trusted_brands check")
            else:
                try:
                    index_data = json.loads(index_path.read_text(encoding="utf-8"))
                    tb_cfg = index_data.get("sections", {}).get("trusted_brands", {})
                    if tb_cfg.get("blocks") or tb_cfg.get("block_order"):
                        fail("templates/index.json sections.trusted_brands must have empty blocks and block_order when hardcoded_brand_highlights_allowed is false")
                    else:
                        ok("templates/index.json sections.trusted_brands has zero hardcoded brand blocks")
                except Exception as exc:
                    fail(f"Trusted brands grounding: cannot parse templates/index.json: {exc}")

            forbidden_re = re.compile(r"\b(West Paw|Farm To Pet|Jeffers)\b|/collections/vendors\?q=", re.IGNORECASE)
            scan_paths: list[Path] = []
            for folder in ("layout", "sections", "snippets", "templates", "config", "locales"):
                base = ROOT / folder
                if base.exists():
                    scan_paths += [p for p in base.rglob("*") if p.is_file() and p.suffix in {".liquid", ".json"}]
            llms_path = ROOT / "docs/llms.txt"
            if llms_path.exists():
                scan_paths.append(llms_path)

            hits: list[str] = []
            for p in sorted(set(scan_paths)):
                txt = p.read_text(encoding="utf-8", errors="ignore")
                m = forbidden_re.search(txt)
                if m:
                    hits.append(f"{p.relative_to(ROOT).as_posix()}: {m.group(0)!r}")
            if hits:
                fail(f"Hardcoded brand highlight violation(s) found: {'; '.join(hits)}")
            else:
                ok(f"Zero hardcoded brand highlights across {len(set(scan_paths))} theme/config/llms files")
    else:
        ok(f"trusted_brands locked with strategy={strategy!r}")


def check_policy_guardrails() -> None:
    """Fail-closed policy checks grounded in CANONICAL_TRUTH.lock.json."""
    lock = json.loads((ROOT / "CANONICAL_TRUTH.lock.json").read_text(encoding="utf-8"))
    sr = lock.get("shipping_and_returns", {})
    if sr.get("status") != "verified_locked":
        fail(f"shipping_and_returns.status must be 'verified_locked', got {sr.get('status')!r}")
        return

    json_ld = (ROOT / "snippets/seo-json-ld.liquid").read_text(encoding="utf-8")
    if "https://schema.org/FreeReturn" in json_ld:
        fail("seo-json-ld.liquid must not emit FreeReturn (15% restocking fee applies)")
    elif "restockingFee" not in json_ld or "15" not in json_ld:
        fail("seo-json-ld.liquid must explicitly model 15% restockingFee")
    elif '"shippingRate"' in json_ld:
        fail("seo-json-ld.liquid must not hardcode a flat shippingRate (rates are calculated at checkout)")
    else:
        ok("seo-json-ld.liquid aligns with locked US checkout-calculated shipping and 15% restocking fee")

    forbidden_re = re.compile(
        r"free shipping (?:on|applies on|over)\s*\$\d+|orders?\s*\$\d+\+|free\s+30-day\s+returns|30-day\s+hassle-free\s+returns|no\s+restocking\s+fees?",
        re.IGNORECASE,
    )
    scan_paths: list[Path] = []
    for folder in ("sections", "snippets", "templates", "config", "locales"):
        base = ROOT / folder
        if base.exists():
            scan_paths += [p for p in base.rglob("*") if p.is_file() and p.suffix in {".liquid", ".json"}]
    scan_paths.append(ROOT / "data/buying_guides_18.json")
    scan_paths.append(ROOT / "docs/llms.txt")

    violations: list[str] = []
    for path in scan_paths:
        text = path.read_text(encoding="utf-8")
        m = forbidden_re.search(text)
        if m:
            violations.append(f"{path.relative_to(ROOT).as_posix()}: {m.group(0)!r}")
    if violations:
        fail(f"Policy guardrail violation(s) found: {'; '.join(violations)}")
    else:
        ok("Theme copy and docs/llms.txt pass all shipping/returns/promo guardrails")


def check_live_store_source_of_truth() -> None:
    """Fail-closed drift gate ensuring homepage guides, counts, and bestsellers read live Shopify objects."""
    lock_path = ROOT / "CANONICAL_TRUTH.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        arch = lock["catalog_and_content_architecture"]
        locked_blog = arch["canonical_blog_handle"]
        locked_collections = arch["canonical_collection_handles"]
    except Exception as exc:
        fail(f"Live source-of-truth: cannot read catalog_and_content_architecture from CANONICAL_TRUTH.lock.json: {exc}")
        return

    if not locked_blog or not isinstance(locked_blog, str) or not locked_collections:
        fail("Live source-of-truth: canonical_blog_handle or canonical_collection_handles missing in CANONICAL_TRUTH.lock.json")
        return

    fg_path = ROOT / "sections/featured-guides.liquid"
    if not fg_path.exists():
        fail("Live source-of-truth: missing sections/featured-guides.liquid")
    else:
        fg_txt = fg_path.read_text(encoding="utf-8")
        has_articles = ".articles" in fg_txt
        has_blog_source = (
            "section.settings.blog" in fg_txt
            or f"blogs['{locked_blog}']" in fg_txt
            or f'blogs["{locked_blog}"]' in fg_txt
        )
        hardcoded_article_urls = sorted(
            set(re.findall(rf"/blogs/{re.escape(locked_blog)}/[a-z0-9][a-z0-9-]*", fg_txt))
        )
        if not has_articles or not has_blog_source:
            fail(
                "sections/featured-guides.liquid must read live blog articles via .articles and section.settings.blog/blogs['"
                + locked_blog
                + "']"
            )
        elif hardcoded_article_urls:
            fail(
                f"sections/featured-guides.liquid must not hardcode article URL(s): {', '.join(hardcoded_article_urls)}"
            )
        else:
            ok(f"sections/featured-guides.liquid reads live '{locked_blog}' articles with zero hardcoded article URLs")

    index_path = ROOT / "templates/index.json"
    if not index_path.exists():
        fail("Live source-of-truth: missing templates/index.json")
    else:
        try:
            index_data = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception as exc:
            fail(f"Live source-of-truth: cannot parse templates/index.json: {exc}")
            index_data = {}

        if index_data:
            fg_cfg = index_data.get("sections", {}).get("featured_guides", {})
            fg_blog = (fg_cfg.get("settings") or {}).get("blog")
            if fg_cfg.get("blocks") or fg_cfg.get("block_order"):
                fail("templates/index.json sections.featured_guides must have empty blocks and block_order")
            elif fg_blog != locked_blog:
                fail(
                    f"templates/index.json sections.featured_guides.settings.blog ({fg_blog!r}) != locked handle {locked_blog!r}"
                )
            else:
                ok(f"templates/index.json sections.featured_guides binds live blog '{locked_blog}' with zero hardcoded blocks")

            fb_cfg = index_data.get("sections", {}).get("featured_bestsellers", {})
            fb_col = (fb_cfg.get("settings") or {}).get("collection")
            allowed_cols = set(locked_collections) | {"all"}
            if not fb_col or fb_col not in allowed_cols:
                fail(
                    f"templates/index.json sections.featured_bestsellers.settings.collection ({fb_col!r}) must be non-empty and in locked collections (+ 'all')"
                )
            else:
                ok(f"templates/index.json sections.featured_bestsellers binds live collection '{fb_col}'")

    fc_path = ROOT / "sections/featured-collection.liquid"
    if not fc_path.exists():
        fail("Live source-of-truth: missing sections/featured-collection.liquid")
    else:
        fc_txt = fc_path.read_text(encoding="utf-8")
        if "collections['all']" not in fc_txt and 'collections["all"]' not in fc_txt:
            fail("sections/featured-collection.liquid must include live fallback collections['all']")
        else:
            ok("sections/featured-collection.liquid includes live collections['all'] fallback")

    hardcoded_count_re = re.compile(
        r"\b(?:Explore\s+)?All\s+\d+\s+(?:Pet\s+)?(?:Buying\s+)?Guides\b"
        r"|\b\d+\s+Pet\s+Buying\s+Guides\b"
        r"|\(\d+\s+(?:Canonical\s+)?(?:Pet\s+)?(?:Buying\s+)?Guides\)",
        re.IGNORECASE,
    )
    dynamic_count_re = re.compile(r"\barticles_count\b")
    scan_paths: list[Path] = []
    for folder in ("layout", "sections", "snippets", "templates", "config", "locales"):
        base = ROOT / folder
        if base.exists():
            scan_paths += [p for p in base.rglob("*") if p.is_file() and p.suffix in {".liquid", ".json"}]
    for extra_rel in ("data/buying_guides_18.json", "docs/llms.txt"):
        extra_path = ROOT / extra_rel
        if extra_path.exists():
            scan_paths.append(extra_path)

    hits: list[str] = []
    for p in sorted(set(scan_paths)):
        txt = p.read_text(encoding="utf-8", errors="ignore")
        m = hardcoded_count_re.search(txt)
        if m:
            hits.append(f"{p.relative_to(ROOT).as_posix()}: {m.group(0)!r}")
        if p.suffix == ".liquid" and p.relative_to(ROOT).parts[0] in {"layout", "sections", "snippets", "templates"}:
            dm = dynamic_count_re.search(txt)
            if dm:
                hits.append(f"{p.relative_to(ROOT).as_posix()}: dynamic {dm.group(0)!r}")
    if hits:
        fail(f"Hardcoded buying guide count(s) or dynamic articles_count found: {'; '.join(hits)}")
    else:
        ok(f"Zero hardcoded buying guide counts or Liquid articles_count prefixes across {len(set(scan_paths))} files")


def _blank_lines_preserving_newlines(match: re.Match[str]) -> str:
    return re.sub(r"[^\n]", " ", match.group(0))


def check_shopify_upload_compatibility() -> None:
    """Fail-closed checks matching Shopify's strict GitHub theme upload validator."""
    # 1. Theme info URLs in config/settings_schema.json must be http:// or https://
    schema_path = ROOT / "config/settings_schema.json"
    url_errors: list[str] = []
    blank_defaults: list[str] = []

    def scan_settings_list(settings: object, source: str) -> None:
        if not isinstance(settings, list):
            return
        for item in settings:
            if not isinstance(item, dict):
                continue
            if "id" in item and "type" in item and "default" in item:
                default_val = item["default"]
                if isinstance(default_val, str) and default_val.strip() == "":
                    blank_defaults.append(f"{source} setting id={item['id']!r} has blank default")

    if not schema_path.exists():
        url_errors.append("Missing config/settings_schema.json")
    else:
        try:
            settings_schema = json.loads(schema_path.read_text(encoding="utf-8"))
            if not isinstance(settings_schema, list):
                url_errors.append("config/settings_schema.json root must be a JSON array")
            else:
                for idx, section in enumerate(settings_schema, 1):
                    if not isinstance(section, dict):
                        continue
                    for url_key in ("theme_documentation_url", "theme_support_url"):
                        if url_key in section:
                            val = section[url_key]
                            if not isinstance(val, str) or not val.startswith(("http://", "https://")):
                                url_errors.append(
                                    f"config/settings_schema.json section {idx}: {url_key} ({val!r}) must start with http:// or https://"
                                )
                    scan_settings_list(section.get("settings"), f"config/settings_schema.json[section {idx}]")
        except Exception as exc:
            url_errors.append(f"Cannot parse config/settings_schema.json: {exc}")

    if url_errors:
        fail(f"Shopify upload theme info URL violation(s): {'; '.join(url_errors)}")
    else:
        ok("config/settings_schema.json theme info URLs use HTTP/HTTPS")

    # 2. Section schemas (sections/*.liquid) must not have blank string defaults
    sections_dir = ROOT / "sections"
    if sections_dir.exists():
        for p in sorted(sections_dir.glob("*.liquid")):
            txt = p.read_text(encoding="utf-8")
            m = re.search(r"\{%\s*schema\s*%\}(.*?)\{%\s*endschema\s*%\}", txt, re.S)
            if not m:
                continue
            try:
                sec_schema = json.loads(m.group(1))
            except Exception:
                continue  # invalid JSON is reported by check_liquid_schemas_and_refs()
            if not isinstance(sec_schema, dict):
                continue
            rel = p.relative_to(ROOT).as_posix()
            scan_settings_list(sec_schema.get("settings"), rel)
            for block in sec_schema.get("blocks") or []:
                if isinstance(block, dict):
                    b_type = block.get("type", "?")
                    scan_settings_list(block.get("settings"), f"{rel}[block:{b_type}]")

    if blank_defaults:
        fail(f"Shopify upload blank schema default(s): {'; '.join(blank_defaults)}")
    else:
        ok("Zero blank string defaults across settings_schema.json and section schemas")

    # 3. Liquid {{ ... }} output tags must not contain nested { or } characters
    curly_hits: list[str] = []
    for p in sorted(ROOT.rglob("*.liquid")):
        txt = p.read_text(encoding="utf-8")
        scan_txt = re.sub(
            r"\{%-?\s*comment\s*-?%\}.*?\{%-?\s*endcomment\s*-?%\}",
            _blank_lines_preserving_newlines,
            txt,
            flags=re.S,
        )
        scan_txt = re.sub(
            r"\{%-?\s*schema\s*-?%\}.*?\{%-?\s*endschema\s*-?%\}",
            _blank_lines_preserving_newlines,
            scan_txt,
            flags=re.S,
        )
        for m in re.finditer(r"\{\{(.*?)\}\}", scan_txt, re.S):
            inner = m.group(1)
            if "{" in inner or "}" in inner:
                line_no = scan_txt.count("\n", 0, m.start()) + 1
                curly_hits.append(f"{p.relative_to(ROOT).as_posix()}:{line_no}")

    if curly_hits:
        fail(f"Shopify upload Liquid output tag contains nested braces: {', '.join(curly_hits)}")
    else:
        ok("Zero nested curly braces inside Liquid {{ ... }} output tags")


def check_canonical_base_hygiene() -> None:
    """Prevent `remove_last: '/'` from corrupting `https://` into `https:/` when no trailing slash exists."""
    targets = ("snippets/seo-meta.liquid", "snippets/seo-json-ld.liquid")
    had_error = False
    for rel in targets:
        path = ROOT / rel
        if not path.exists():
            fail(f"Canonical URL hygiene: missing {rel}")
            had_error = True
            continue
        text = path.read_text(encoding="utf-8")
        if re.search(r"remove_last\s*:\s*['\"]\/['\"]", text):
            fail(
                f"{rel}: uses `remove_last: '/'` which corrupts `https://` into `https:/` "
                "when settings.canonical_domain has no trailing slash"
            )
            had_error = True
        if "canonical_base" not in text or "slice: -1, 1" not in text:
            fail(f"{rel}: missing `slice: -1, 1` trailing-slash guard when defining canonical_base")
            had_error = True
    if not had_error:
        ok("seo-meta.liquid and seo-json-ld.liquid strip optional trailing '/' safely without remove_last: '/'")


def main() -> int:
    check_json_files()
    check_liquid_schemas_and_refs()
    check_liquid_syntax_and_locales()
    check_balanced_liquid_tags()
    check_shopify_upload_compatibility()
    check_contrast_tokens()
    check_no_overlays()
    check_wcag_guards()
    check_seo_and_geo()
    check_canonical_base_hygiene()
    check_collection_grounding()
    check_blog_grounding()
    check_article_grounding()
    check_trusted_brands_grounding()
    check_live_store_source_of_truth()
    check_policy_guardrails()
    check_required_deliverables()

    print("=== Pet Supply USA Theme Validation Report ===")
    for msg in PASSED:
        print(f"  [PASS] {msg}")
    for msg in ERRORS:
        print(f"  [FAIL] {msg}")
    print(f"\nSummary: {len(PASSED)} passed, {len(ERRORS)} failed")
    return 1 if ERRORS else 0


if __name__ == "__main__":
    sys.exit(main())
