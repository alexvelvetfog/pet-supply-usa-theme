# Pet Supply USA — Live Catalog & Buying Guides Audit Report

- **Store:** `petssupplyusa.myshopify.com`
- **Public Fetch Status:** OK
- **Active Products Discovered:** 121
- **Collections Discovered:** 16
- **Blog / Guide URLs Discovered:** 1

## 1. Core Theme Collections Parity

| Collection Handle | Status |
|---|---|
| `/collections/dogs` | MISSING — create or map in Shopify Admin |
| `/collections/cats` | MISSING — create or map in Shopify Admin |
| `/collections/tough-chewers` | MISSING — create or map in Shopify Admin |
| `/collections/calming-lick-mats` | MISSING — create or map in Shopify Admin |
| `/collections/washable-beds` | MISSING — create or map in Shopify Admin |
| `/collections/single-ingredient-treats` | MISSING — create or map in Shopify Admin |
| `/collections/grooming-essentials` | MISSING — create or map in Shopify Admin |

## 2. Vendor Breakdown

| Vendor | Product Count | Trusted Brand Highlight |
|---|---:|---|
| `Farm To Pet` | 16 | Yes |
| `Jeffers` | 13 | Yes |
| `HOLI` | 12 | No (review naming hygiene) |
| `West Paw` | 12 | Yes |
| `Cleo&Hooman` | 6 | No (review naming hygiene) |
| `Cozy Kawaii` | 5 | No (review naming hygiene) |
| `Dog.Dog.Cat.` | 4 | No (review naming hygiene) |
| `Midfox` | 4 | No (review naming hygiene) |
| `WACKYstore` | 4 | No (review naming hygiene) |
| `Derby Originals` | 3 | No (review naming hygiene) |
| `FURLOU` | 3 | No (review naming hygiene) |
| `GPCA` | 3 | No (review naming hygiene) |
| `American Dog` | 2 | No (review naming hygiene) |
| `Furr Baby Gifts` | 2 | No (review naming hygiene) |
| `Peached Pups` | 2 | No (review naming hygiene) |
| `Sniff and Shift` | 2 | No (review naming hygiene) |
| `Vibhsa` | 2 | No (review naming hygiene) |
| `Bad Dog Gang` | 1 | No (review naming hygiene) |
| `Bestia Dog Sport` | 1 | No (review naming hygiene) |
| `Deal US` | 1 | No (review naming hygiene) |
| `Dr. Ruth Roberts` | 1 | No (review naming hygiene) |
| `Draw it Out®` | 1 | No (review naming hygiene) |
| `EZwhelp` | 1 | No (review naming hygiene) |
| `Fig & Friends` | 1 | No (review naming hygiene) |
| `JoyFull Pet` | 1 | No (review naming hygiene) |
| `Mila & Rose ®` | 1 | No (review naming hygiene) |
| `Pantry Products` | 1 | No (review naming hygiene) |
| `Paw Power Nutrition` | 1 | No (review naming hygiene) |
| `Pet Life` | 1 | No (review naming hygiene) |
| `Pet Supply Collective` | 1 | No (review naming hygiene) |
| `Spoiled Pets` | 1 | No (review naming hygiene) |
| `Sweet ʻŌkole Soap` | 1 | No (review naming hygiene) |
| `The Blissful Dog` | 1 | No (review naming hygiene) |
| `The Hoof & Paw Co.` | 1 | No (review naming hygiene) |
| `The Original Poop Bags®️` | 1 | No (review naming hygiene) |
| `The Pet Gourmet®` | 1 | No (review naming hygiene) |
| `Up Dog Shop` | 1 | No (review naming hygiene) |
| `Virozone` | 1 | No (review naming hygiene) |
| `beyondGREEN biotech™` | 1 | No (review naming hygiene) |
| `covers4phones` | 1 | No (review naming hygiene) |
| `coziwow` | 1 | No (review naming hygiene) |
| `hundhaus.dog` | 1 | No (review naming hygiene) |
| `rōmng` | 1 | No (review naming hygiene) |

## 3. Data Quality Gaps (Actionable Backfill Queue)

- **Products missing image `alt` text:** 121
- **Products with blank variant SKU(s):** 0
- **`USA Sourced` tag candidates (missing tag):** 32
- **`pet_supply.*` metafields (`best_for`, `materials_ingredients`, `care_washability`):** Run `python scripts/audit_catalog.py --admin` with `.env` token to verify exact live coverage.

### Top 20 Products Missing Alt Text

- `/products/chicken-cat-treats` — Chicken Cat Treats (1/1 missing)
- `/products/turkey-crumbles-grain-free-cat-treats` — Turkey Crumbles Grain-Free Cat Treats (7/7 missing)
- `/products/prebiotic-tuna-squeeze-treats-for-cats-24-packets` — Prebiotic Tuna Squeeze Treats for Cats - 24 Packets (7/7 missing)
- `/products/bio-based-dog-poop-bags-starter-pack` — bio-based dog poop bags starter pack (10/10 missing)
- `/products/park-station-dog-waste-bags-single-pull-9-x-13-in` — Park Station Dog Waste Bags, Single-Pull, 9 x 13 in (5/5 missing)
- `/products/grenade-dog-waste-bag-dispenser` — Grenade Dog Waste Bag Dispenser (4/4 missing)
- `/products/natural-pet-paw-balm-moisturizing-paw-salve-for-dogs-or-cats` — Natural Pet Paw Balm, Moisturizing Paw Salve for Dogs or Cats (4/4 missing)
- `/products/puppy-paw-protector-dog-paw-wax-wound-balm` — Puppy Paw Protector - Dog Paw Wax + Wound Balm (1/1 missing)
- `/products/manuka-honey-salve-for-dogs-horses` — Manuka Honey Salve for Dogs & Horses (4/4 missing)
- `/products/blissful-paw®-butter-moisturizes-rough-dry-paw-pads` — Blissful Paw® Butter Moisturizes Rough, Dry Paw Pads (6/6 missing)
- `/products/winter-dog-jacket-with-built-in-harness-warm-windproof-coat` — Winter Dog Jacket with Built-in Harness – Warm Windproof Coat (8/8 missing)
- `/products/winter-dog-down-jacket-vest-warm-thick-coat-for-small-to-medium-dogs` — Winter Dog Down Jacket Vest – Warm Thick Coat for Small to Medium Dogs (6/6 missing)
- `/products/pet-life-®-aspen-winter-white-3m-insulated-fashion-pet-parka-dog-coat` — Pet Life ® Aspen Winter-White 3M Insulated Fashion Pet Parka Dog Coat (8/8 missing)
- `/products/truelove-waterproof-reflective-dog-winter-coat-tlg2372` — TrueLove Waterproof Reflective Dog Winter Coat TLG2372 (23/23 missing)
- `/products/truelove-mt-tallac-winter-dog-coat-tlg2371-waterproof-with-3m-scotchlite-reflective` — TrueLove Mt. Tallac Winter Dog Coat TLG2371 - Waterproof with 3M Scotchlite Reflective (13/13 missing)
- `/products/derby-originals-adjust-to-fit-horse-tough-reflective-600d-waterproof-ripstop-nylon-winter-dog-coat-150g-polyfil-with-one-year-warranty` — Derby Originals Adjust-to-Fit Horse-Tough Reflective 600D Waterproof Ripstop Nylon Winter Dog Coat 150g Polyfil with One Year Warranty (38/38 missing)
- `/products/derby-originals-ruff-pup-1200d-medium-weight-winter-dog-coat-with-neck-cover-220g-and-harness-compatible-opening` — Derby Originals Ruff Pup 1200D Medium Weight Winter Dog Coat with Neck Cover 220g and Harness Compatible Opening (12/12 missing)
- `/products/black-white-slip-resistant-paw-print-pad-mat-2-pack` — Black & White Slip Resistant Paw Print Pad/Mat, 2 Pack (9/9 missing)
- `/products/cooling-dog-bed-mat` — Cooling Dog Bed Mat (15/15 missing)
- `/products/bestia-dog-sport-dual-handle-leash` — BESTIA DOG SPORT dual handle leash (13/13 missing)

### Top 20 Products Missing Variant SKUs

- None discovered.

### Discovered Existing Blog / Guide URLs

- https://petssupplyusa.myshopify.com/blogs/pet-guides

## 4. Next Step — Review & Bulk Backfill

1. `drafts/quarantine_catalog_review.csv` lists every product with blank `pet_supply.*` fields and `review_status=quarantine_review`. No values are inferred.
2. For each product, fill fields only from a primary source (manufacturer label/spec sheet), set `verified_source`, set `review_status=verified`, and copy verified rows to a CSV outside `drafts/` (e.g. `data/catalog_backfill_verified.csv`).
3. Add `SHOPIFY_ADMIN_TOKEN` to `.env` (see `docs/SHOPIFY_ADMIN_RUNBOOK.md`).
4. Dry-run (runs the quarantine gate; exit 1 on any unverified row): `python scripts/audit_catalog.py --backfill data/catalog_backfill_verified.csv`
5. Apply: `python scripts/audit_catalog.py --backfill data/catalog_backfill_verified.csv --apply`
