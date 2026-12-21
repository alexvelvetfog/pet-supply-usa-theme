# DETERMINISTIC_ENGINEERING_STANDARD.md

**Status:** Canonical Repository Contract (Agent: READ-ONLY unless explicitly authorized by human owner)  
**Purpose:** Eliminate probabilistic drift, false-green validation gates, context rot, and silent data corruption across all AI-assisted software, content, media, and compliance repositories.

---

## 1. Core Axioms: Probabilistic Drafts vs. Deterministic Assets

1. **AI Proposes; Pure Code Compiles and Verifies.**
   - Every LLM output, heuristic classification, and unpinned live scrape is an **untrusted Stage-0 probabilistic draft**. No probabilistic output may deploy directly to production, external APIs, storefronts, or ledgers.
   - A **deterministic asset** `y` must satisfy two invariants:
     - **Reproducibility:** `y = F(x, v)` where `x` is an immutable input pinned by SHA-256 digest, `v` is a pinned pure-function compiler/schema version, and repeated runs produce byte-identical output (`SHA256(rebuilt) == SHA256(committed)`).
     - **Decidable Validity:** Every invariant `P(y)` evaluates deterministically against formal schemas, exact math, and pinned ground truth, exiting `0` if and only if all checks pass and `1` on any violation.
2. **No Unchecked Agent Swarms.**
   - Never chain multiple probabilistic steps or sub-agents without a hard, deterministic validation gate between stages. Unverified probabilities compound drift exponentially rather than improving accuracy.

---

## 2. Agent Operating Discipline & Context Hygiene

1. **Read-Only Audit First.**
   - Before proposing plans, refactors, or fixes in any unfamiliar or updated folder, run a strictly read-only inspection of actual files on disk. Never mutate files, run `--apply`, or trigger external uploads during discovery.
2. **Zero Assumptions (Ask-Don't-Assume).**
   - Never guess missing file paths, schemas, business policies, API credentials, or domain facts. If source context is missing or ambiguous, stop and ask the human operator before generating code or data.
3. **Clinical Reporting Only (No Sycophancy or Persona Drift).**
   - Report verified file paths, exact command outputs, exit codes, and defects factually. Do not use persuasive filler, hype, roleplay personas, or unverified confidence when summarizing risks.
4. **Short Stints & Single-Slice Scope.**
   - Execute one tightly scoped work slice per session to prevent U-shaped mid-context memory degradation. Do not bundle unrelated refactors into a single turn.
5. **Two-Room Separation & Plain-Text Archiving.**
   - Treat external chat strategy sessions as read-only brainstorming; only version-controlled plain text (`.md`, `.json`, `.schema.json`, `.py`, `.ts`) on disk is authoritative. Never store reusable prompts, specs, or configs as screenshots/PNGs.

---

## 3. Universal 3-File Repository Containment Standard

Every repository must maintain these three root-level control files:

| File | Owner / Permissions | Function |
|---|---|---|
| `CANONICAL_TRUTH.lock.json` *(or domain lock, e.g., `store_policy.lock.json`)* | **Human-locked** (Agent: READ-ONLY) | Single source of truth for non-negotiable business policies, pricing/shipping/tax rules, ADA color palettes, archival specs, and account/channel bindings. |
| `DETERMINISTIC_ENGINEERING_STANDARD.md` | **Human-locked** (Agent: READ-ONLY) | This engineering contract defining schemas, compilation rules, gate honesty requirements, and execution boundaries. |
| `BATON_PASS.md` | **Overwritten per slice** (<= 50 lines) | Compact state handoff containing *only*: (1) current Git commit hash, (2) last verified passing gates, (3) known open defects/quarantined items, and (4) the single next scoped task. Never append indefinitely. |

**Mandatory End-of-Turn Demarcation:**
- At the end of each work slice, the agent stops after running read-only validators and updating `BATON_PASS.md`.
- **The human operator** executes PowerShell `git status`, `git diff`, and `git commit` to stamp a clean cryptographic checkpoint before starting a fresh session.

---

## 4. The 5-Stage Deterministic Promotion Pipeline

All deployable assets must progress sequentially through these five stages:

1. **Stage 0 — Probabilistic Draft (Isolated):** Rough prose, LLM suggestions, or exploratory heuristics live strictly in `drafts/` (excluded from deployment scripts).
2. **Stage 1 — Canonical Structured IR + Formal Schema (`G-SCHEMA`):** Promote approved drafts into typed JSON/YAML validated against strict `schemas/*.schema.json` (`additionalProperties: false`, explicit bounds, enums, and a **zero-placeholder invariant** rejecting strings like `TBD`, `TODO`, `verify label`, `review specs`, or `check dimensions`).
3. **Stage 2 — Grounded Fact & Domain-Constraint Proof (`G-GROUND`):** Verify all references (product handles, collection handles, media hashes, tax jurisdictions, archival IDs) against a SHA-256 pinned ground-truth snapshot. Enforce domain disjointness axioms (e.g., food/treats cannot inherit plastic/dishwasher-safe properties; non-existent collections fail build).
4. **Stage 3 — Pure-Function Deterministic Compilation (`G-REPRO`):** Compile derived outputs (HTML bodies, `llms.txt`, CSVs, JSON-LD, video renders) via pure scripts reading only locked IR + `CANONICAL_TRUTH.lock.json` + pinned binary assets (fixed timestamps/sorting/encoding flags). CI must re-run compilation and assert byte-for-byte SHA-256 identity against committed artifacts.
5. **Stage 4 — Content-Addressed Provenance Lock (`G-PROOF`):** Record SHA-256 digests of all inputs, compiler versions, and compiled outputs in `asset_provenance.lock.json`. Deployment scripts (`--apply`) must refuse any asset whose status is not explicitly `locked` with matching hashes.
6. **Stage 5 — Idempotent Deployment & Live Post-Condition Proof (`G-LIVE`):** Apply changes safely and prove live production state with strict fail-closed probes.

---

## 5. Gate Integrity Rules (Eliminating Security Theater)

1. **Test Real Artifacts Only.**
   - Validators must parse real production files (`base.css`, `settings_data.json`, rendered templates, actual compiled `.mp4`/JSON-LD output)—never hardcoded duplicate values inside test scripts and never disconnected mock HTML unless explicitly paired with real-template rendering.
2. **Fail-Closed Exit Codes.**
   - Never print contradictory `[FAIL]` followed by `[PASS]`.
   - In `--strict` / CI / release-gate modes, **any warning (`WARN > 0`), connection failure (`HTTP 0`), missing asset, or skipped check must return non-zero exit code (`1`)**.
3. **Poison-Pill Calibration (Mandatory for Every New or Edited Gate).**
   - A green `[PASS]` is meaningless until the gate is proven to fail on bad data.
   - Whenever creating or modifying a validator, temporarily feed one intentionally broken input (e.g., failing WCAG contrast hex, misclassified SKU attribute, overflowing HUD caption, broken link), verify the gate exits `1`, log that proof, and revert the poison pill.
4. **Quarantine Instead of Guessing.**
   - Scripts and agents are strictly prohibited from guessing missing domain facts via keyword or vendor-name heuristics.
   - Any record missing verified primary source data must route automatically to a `quarantine_review` queue and hard-block `--apply` until a human supplies and locks the real fact.
5. **Pre-Deploy vs. Live Correlation Split.**
   - Separate **Offline Pre-Deploy Gates** (CI schema, grounding, compilation, rendered-DOM checks) from **Live Post-Deploy Cutover Gates** (DNS, WAF/robots, live Shopify Admin state, live HTTP/JSON-LD probes).
   - Treat every production failure, failed test, or correlation mismatch as diagnostic telemetry: identify which missing gate or uncalibrated mock allowed the defect through, add a permanent regression test, and lock it before resuming feature work.

---

## 6. Safe Execution Boundaries & Risk-Tiered Rigor

1. **Idempotency Required.**
   - Every external mutation or `--apply` script must be idempotent: if it crashes mid-execution and is re-run, it must converge to the exact same single state without creating duplicate articles, SKUs, uploads, or ledger entries.
2. **Automatic Pre-Mutation Rollback Snapshot.**
   - Before mutating any live external system (Shopify Admin, Cloudflare DNS, YouTube queues, databases), save a timestamped local snapshot of the pre-change state and provide a tested single-command rollback path.
3. **Risk-Tiered Assurance Levels (Match Gate Strictness to Blast Radius):**
   - **Tier A — Maximum Deterministic Proof (Zero Guessing / Zero Tolerance):** Accounting ledgers, rooftop district sales tax math (e.g., CDTFA GIS rates), regulatory/METRC compliance, ADA/WCAG legal compliance, live catalog/pricing mutations, and account/channel OAuth locks.
   - **Tier B — Schema, Grounding & Reproducibility Gates:** Buying guides, SEO metadata, JSON-LD, `llms.txt`, and compiled media/video render manifests.
   - **Tier C — Lightweight Hygiene:** Early creative ideation and rough drafts (strictly confined to `drafts/`, never eligible for `--apply`).

---

## 7. Required End-of-Turn Agent Report Format

At the close of every work slice, output only this factual checklist before handing off to the human operator:

- **Scope Executed:** Exact single task completed and files modified (or `NONE — READ-ONLY`).
- **Truth & Schema Grounding:** Confirmation that `CANONICAL_TRUTH.lock.json` was read unmodified and no unverified heuristics were introduced.
- **Gates Executed:** Exact commands run and verbatim exit codes (`0` or `1`).
- **Poison-Pill Proof:** *(Required if any validator was added/edited)* Exact defect injected, observed exit code (`1`), and confirmation of revert.
- **Quarantined Items:** Count and location of any records held for human verification.
- **Next Human Step:** Confirmation that `BATON_PASS.md` is updated and repository is ready for PowerShell `git status` / `git diff` / `git commit`.
