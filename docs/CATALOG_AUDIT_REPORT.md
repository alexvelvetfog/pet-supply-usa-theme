# Pet Supply USA — Live Catalog & Buying Guides Audit Report

- **Store:** `petssupplyusa.myshopify.com`
- **Public Fetch Status:** OK
- **Active Products Discovered:** 128
- **Collections Discovered:** 16
- **Blog / Guide URLs Discovered:** 19

## 1. Locked Collections vs. Live Shopify

| Collection Handle (CANONICAL_TRUTH.lock.json) | Live Status |
|---|---|
| `/collections/apparel` | PRESENT |
| `/collections/cat-beds` | PRESENT |
| `/collections/cat-toys` | PRESENT |
| `/collections/cat-treats` | PRESENT |
| `/collections/chews-and-antlers` | PRESENT |
| `/collections/dog-beds` | PRESENT |
| `/collections/food-bowls-and-lick-mats` | PRESENT |
| `/collections/frontpage` | PRESENT |
| `/collections/health-and-first-aid` | PRESENT |
| `/collections/home-cleanup` | PRESENT |
| `/collections/leashes` | PRESENT |
| `/collections/shampoo-and-conditioner` | PRESENT |
| `/collections/tasty-treats` | PRESENT |
| `/collections/toys` | PRESENT |
| `/collections/vitamins-and-supplements` | PRESENT |
| `/collections/winter-dog-gear` | PRESENT |

## 2. Vendor Breakdown

| Vendor | Product Count | Trusted Brand Highlight |
|---|---:|---|
| `Farm To Pet` | 16 | Dynamic (live shop.vendors) |
| `Jeffers` | 14 | Dynamic (live shop.vendors) |
| `HOLI` | 12 | Dynamic (live shop.vendors) |
| `West Paw` | 12 | Dynamic (live shop.vendors) |
| `Cleo&Hooman` | 6 | Dynamic (live shop.vendors) |
| `Cozy Kawaii` | 5 | Dynamic (live shop.vendors) |
| `Dog.Dog.Cat.` | 4 | Dynamic (live shop.vendors) |
| `Midfox` | 4 | Dynamic (live shop.vendors) |
| `WACKYstore` | 4 | Dynamic (live shop.vendors) |
| `Derby Originals` | 3 | Dynamic (live shop.vendors) |
| `FURLOU` | 3 | Dynamic (live shop.vendors) |
| `GPCA` | 3 | Dynamic (live shop.vendors) |
| `American Dog` | 2 | Dynamic (live shop.vendors) |
| `Furr Baby Gifts` | 2 | Dynamic (live shop.vendors) |
| `Peached Pups` | 2 | Dynamic (live shop.vendors) |
| `Sell My Stuff` | 2 | Dynamic (live shop.vendors) |
| `Sniff and Shift` | 2 | Dynamic (live shop.vendors) |
| `Vibhsa` | 2 | Dynamic (live shop.vendors) |
| `Virozone` | 2 | Dynamic (live shop.vendors) |
| `beyondGREEN biotech™` | 2 | Dynamic (live shop.vendors) |
| `Bestia Dog Sport` | 1 | Dynamic (live shop.vendors) |
| `Deal US` | 1 | Dynamic (live shop.vendors) |
| `Dr. Ruth Roberts` | 1 | Dynamic (live shop.vendors) |
| `Draw it Out®` | 1 | Dynamic (live shop.vendors) |
| `EasyOptionXY` | 1 | Dynamic (live shop.vendors) |
| `Fig & Friends` | 1 | Dynamic (live shop.vendors) |
| `Jane's Pet Boutique` | 1 | Dynamic (live shop.vendors) |
| `JoyFull Pet` | 1 | Dynamic (live shop.vendors) |
| `Mila & Rose ®` | 1 | Dynamic (live shop.vendors) |
| `Pantry Products` | 1 | Dynamic (live shop.vendors) |
| `Paw Power Nutrition` | 1 | Dynamic (live shop.vendors) |
| `Pet Life` | 1 | Dynamic (live shop.vendors) |
| `Pet Supply Collective` | 1 | Dynamic (live shop.vendors) |
| `Professor Amos USA` | 1 | Dynamic (live shop.vendors) |
| `Spoiled Pets` | 1 | Dynamic (live shop.vendors) |
| `Sweet ʻŌkole Soap` | 1 | Dynamic (live shop.vendors) |
| `The Blissful Dog` | 1 | Dynamic (live shop.vendors) |
| `The Hoof & Paw Co.` | 1 | Dynamic (live shop.vendors) |
| `The Original Poop Bags®️` | 1 | Dynamic (live shop.vendors) |
| `The Pet Gourmet®` | 1 | Dynamic (live shop.vendors) |
| `The zoomie zone` | 1 | Dynamic (live shop.vendors) |
| `Up Dog Shop` | 1 | Dynamic (live shop.vendors) |
| `covers4phones` | 1 | Dynamic (live shop.vendors) |
| `coziwow` | 1 | Dynamic (live shop.vendors) |
| `hundhaus.dog` | 1 | Dynamic (live shop.vendors) |
| `rōmng` | 1 | Dynamic (live shop.vendors) |

## 3. Data Quality Gaps (Actionable Backfill Queue)

- **Products missing image `alt` text:** 128
- **Products with blank variant SKU(s):** 0
- **Products held in quarantine review (no verified source yet):** 128
- **`pet_supply.*` metafields (`best_for`, `materials_ingredients`, `care_washability`):** Run `python scripts/audit_catalog.py --admin` with `.env` token to verify exact live coverage.

### Top 20 Products Missing Alt Text

- `/products/exus-pet-odor-eliminator-spray-black-edition` — Exus Pet Odor Eliminator Spray, Black Edition (2/2 missing)
- `/products/boutique-handbag-dog-waste-poop-bag-holder` — Boutique Handbag Dog Waste Poop Bag Holder (9/9 missing)
- `/products/professor-amos-fast-microbial-odor-eliminator-concentrated-kit-16oz-final-quanitities` — Professor Amos Fast Microbial Odor Eliminator Concentrated Kit 16oz. - FINAL QUANITITIES (10/10 missing)
- `/products/long-handle-dog-poop-scooper-with-built-in-bag-dispenser-abs-pet-waste-picker-clip-no-bend-pooper-scooper` — Long Handle Dog Poop Scooper with Built-In Bag Dispenser, ABS Pet Waste Picker Clip, No-Bend Pooper Scooper (5/5 missing)
- `/products/dog-poop-bag-holder-with-leash-clip-snap-lock-one-hand-dispenser-for-dog-walking-comes-with-15-waste-bags` — Dog Poop Bag Holder with Leash Clip, Snap‑Lock One‑Hand Dispenser for Dog Walking, Comes with 15 Waste Bags (9/9 missing)
- `/products/single-pull-dog-waste-bag-dispenser-wall-or-pole-mount` — Single-Pull Dog Waste Bag Dispenser, Wall or Pole Mount (10/10 missing)
- `/products/millers-forge-pet-nail-clippers-with-safety-guard` — Millers Forge Pet Nail Clippers with Safety Guard (1/1 missing)
- `/products/snoozer-lookout-i-car-seat-dog-car-seats-for-small-dogs-puppy-booster-bed-for-small-medium-sized-pets-up-to-25-lbs-elevated-washable-medium-black-quilted` — Snoozer Lookout I Dog Car Seat, Medium – Black Quilted (5/5 missing)
- `/products/pet-bed-large-dog-golden-retriever-dog-thickening-cushion` — Pet Bed Large Dog Golden Retriever Dog Thickening Cushion (7/7 missing)
- `/products/chicken-cat-treats` — Chicken Cat Treats (1/1 missing)
- `/products/turkey-crumbles-grain-free-cat-treats` — Turkey Crumbles Grain-Free Cat Treats (7/7 missing)
- `/products/prebiotic-tuna-squeeze-treats-for-cats-24-packets` — Prebiotic Tuna Squeeze Treats for Cats - 24 Packets (7/7 missing)
- `/products/bio-based-dog-poop-bags-starter-pack` — bio-based dog poop bags starter pack (10/10 missing)
- `/products/park-station-dog-waste-bags-single-pull-9-x-13-in` — Park Station Dog Waste Bags, Single-Pull, 9 x 13 in (5/5 missing)
- `/products/natural-pet-paw-balm-moisturizing-paw-salve-for-dogs-or-cats` — Natural Pet Paw Balm, Moisturizing Paw Salve for Dogs or Cats (4/4 missing)
- `/products/puppy-paw-protector-dog-paw-wax-wound-balm` — Puppy Paw Protector - Dog Paw Wax + Wound Balm (1/1 missing)
- `/products/manuka-honey-salve-for-dogs-horses` — Manuka Honey Salve for Dogs & Horses (4/4 missing)
- `/products/blissful-paw®-butter-moisturizes-rough-dry-paw-pads` — Blissful Paw® Butter Moisturizes Rough, Dry Paw Pads (6/6 missing)
- `/products/winter-dog-jacket-with-built-in-harness-warm-windproof-coat` — Winter Dog Jacket with Built-in Harness – Warm Windproof Coat (8/8 missing)
- `/products/winter-dog-down-jacket-vest-warm-thick-coat-for-small-to-medium-dogs` — Winter Dog Down Jacket Vest – Warm Thick Coat for Small to Medium Dogs (6/6 missing)

### Top 20 Products Missing Variant SKUs

- None discovered.

### Discovered Existing Blog / Guide URLs

- https://petssupplyusa.myshopify.com/blogs/pet-guides
- https://petssupplyusa.myshopify.com/blogs/pet-guides/compostable-dog-poop-bags
- https://petssupplyusa.myshopify.com/blogs/pet-guides/elk-antler-vs-bully-stick
- https://petssupplyusa.myshopify.com/blogs/pet-guides/hands-free-and-reflective-dog-leashes
- https://petssupplyusa.myshopify.com/blogs/pet-guides/hideaway-vs-open-cat-beds
- https://petssupplyusa.myshopify.com/blogs/pet-guides/how-to-choose-a-fragrance-free-dog-shampoo
- https://petssupplyusa.myshopify.com/blogs/pet-guides/how-to-choose-a-heated-cat-bed
- https://petssupplyusa.myshopify.com/blogs/pet-guides/how-to-choose-a-no-pull-dog-harness
- https://petssupplyusa.myshopify.com/blogs/pet-guides/how-to-choose-a-washable-dog-bed
- https://petssupplyusa.myshopify.com/blogs/pet-guides/how-to-choose-fetch-toys-for-active-dogs
- https://petssupplyusa.myshopify.com/blogs/pet-guides/how-to-pick-a-puzzle-toy-for-your-dog
- https://petssupplyusa.myshopify.com/blogs/pet-guides/indoor-cat-enrichment-toys
- https://petssupplyusa.myshopify.com/blogs/pet-guides/lick-mat-vs-slow-feeder-bowl
- https://petssupplyusa.myshopify.com/blogs/pet-guides/new-dog-essentials-checklist
- https://petssupplyusa.myshopify.com/blogs/pet-guides/new-puppy-checklist-essential-supplies
- https://petssupplyusa.myshopify.com/blogs/pet-guides/portable-dog-mats-for-place-training
- https://petssupplyusa.myshopify.com/blogs/pet-guides/salmon-oil-for-dogs
- https://petssupplyusa.myshopify.com/blogs/pet-guides/sisal-cat-scratcher-and-nail-file-enrichment
- https://petssupplyusa.myshopify.com/blogs/pet-guides/waterproof-winter-dog-coats-size-and-style

## 4. Next Step — Review & Bulk Backfill

1. `drafts/quarantine_catalog_review.csv` lists every product with blank `pet_supply.*` fields and `review_status=quarantine_review`. No values are inferred.
2. For each product, fill fields only from a primary source (manufacturer label/spec sheet), set `verified_source`, set `review_status=verified`, and copy verified rows to a CSV outside `drafts/` (e.g. `data/catalog_backfill_verified.csv`).
3. Add `SHOPIFY_ADMIN_TOKEN` to `.env` (see `docs/SHOPIFY_ADMIN_RUNBOOK.md`).
4. Dry-run (runs the quarantine gate; exit 1 on any unverified row): `python scripts/audit_catalog.py --backfill data/catalog_backfill_verified.csv`
5. Apply: `python scripts/audit_catalog.py --backfill data/catalog_backfill_verified.csv --apply`
