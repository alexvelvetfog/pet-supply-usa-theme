# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `d049fc6`; Slice 14 uncommitted checkpoint ready for human commit).
- Remote/main sync: `main` and `origin/main` fast-forwarded and pushed to `d049fc6` (`83ee709..d049fc6`).
- Modified files (Slice 14 Scope B — Targeted Fail-Closed Guide Sync):
  `scripts/migrate_buying_guides.py`, `tests/test_rollback_snapshots.py`, `BATON_PASS.md`.
- Local/gitignored: `node_modules/` installed via `npm ci`; `data/public_store_snapshot.json`. `package-lock.json` unmodified.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: read unmodified.

## 2. Last Verified Passing Gates
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 44 tests in 0.817s`, `OK`; includes 4 new tests in `tests/test_rollback_snapshots.py` covering `--handles` subset apply/rollback, unknown/blank handle rejection, `metafieldsSet` `userErrors` fail-closed, and unresolved featured product fail-closed).
- `python scripts/validate_theme.py`: exit `0` (`48 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`18 guides, 0 errors, 0 warnings`).
- `python scripts/migrate_buying_guides.py --dry-run --handles compostable-dog-poop-bags portable-dog-mats-for-place-training`: exit `0` (`Selected 2 target guide(s): compostable-dog-poop-bags, portable-dog-mats-for-place-training`).
- Poison-pill proof — `python scripts/migrate_buying_guides.py --dry-run --handles invalid-poison-handle`: exit `1` (`ERROR: Unknown or non-canonical handle(s): invalid-poison-handle`).
- Retained prior gates (theme/CSS/templates/live store unchanged in Slice 14): Slice 13 `python scripts/audit_catalog.py --verify-store --strict` exit `0` (`5 PASS, 0 WARN, 0 FAIL`); Slice 12 `npm run lint:theme` exit `0`, `npx playwright test tests/a11y.spec.ts` exit `0` (`18 passed`).

## 3. Known Open Defects & Quarantined Items
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `.env` absent in this worktree (`ENV_EXISTS=False`): live Shopify Admin sync for `compostable-dog-poop-bags` and `portable-dog-mats-for-place-training` awaits human `.env` setup, `python scripts/shopify_setup.py --dry-run`, and `python scripts/migrate_buying_guides.py --apply --handles compostable-dog-poop-bags portable-dog-mats-for-place-training`.
- Unpublished Shopify staging theme connection/preview on `alexvelvetfog/pet-supply-usa-theme` (`main` at `d049fc6`) awaits human QA (`hero-pet-pathway.liquid` `.pathway-card__cta`, `main-404.liquid`, filters, PDP, cart drawer, `/pages/accessibility`, `/blogs/pet-guides/<handle>`).

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Slice 15 (Live Staging QA & 2-Guide Sync):** commit Slice 14, connect `alexvelvetfog/pet-supply-usa-theme` (`main`) as an Unpublished staging theme in Shopify Admin, configure `.env` locally, and run/authorize `python scripts/shopify_setup.py --dry-run` + `python scripts/migrate_buying_guides.py --apply --handles compostable-dog-poop-bags portable-dog-mats-for-place-training`.
