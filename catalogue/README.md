# Catalogue data

`catalogue.json` is the source copy of the product catalogue. The site does not serve it from here: it is uploaded to the catalogue S3 bucket and fetched through CloudFront by `/catalogue`. `public/config.js` picks the URL by hostname, so staging reads `test/catalogue.json` and production reads `catalogue.json`.

## Format

`collections` (optional) lists named groups, in tab order: `{ "id": "classic", "name": "Classic range" }`. `products` holds one entry per scent:

- `slug`: unique, lowercase, hyphens only.
- `collection` (optional): the `id` of a collection. The product then appears in that collection's tab, whatever its sizes. Without it, the product is grouped by type (Sprays or Rollers).
- `name`, `brand`: shown as text. `notes` (optional) is shown below the brand.
- `variants`: one per size.
  - `type`: `spray`, `roller` or `attar`.
  - `size_ml`: a number.
  - `price` (optional): Australian dollars. Leave it out to show no price.
  - `in_stock`: `true` or `false`.
  - `photo` (optional): a path in the bucket, relative to the JSON file, such as `images/sultan-35ml.webp`.
- `photo` (optional): used when a variant has no photo of its own.
- `hidden` (optional): `true` keeps the product off the page, for drafts.

The page has a tab for each group: Sprays and Rollers first (for products with no `collection`; `roller` and `attar` sizes go under Rollers), then one tab per collection that has products. A scent sold as both a spray and a roller appears in each tab with that tab's sizes and photo. Products are listed by name, and each shows its brand, so several brands can share the page.

Photos are 600 × 800 portrait WebP, named `<slug>-<roller|NNml>.webp`, for example `sultan-35ml.webp` or `selfie-12ml.webp`. `convert_photos.py` makes them.

## Adding products without touching stock

`merge_catalogue.py` adds new products and collections to the live file and leaves every existing size, price and `in_stock` value as it is. See `docs/catalogue/commands.md`.

## Marking a size out of stock

The quickest way is `set_stock.py`, which flips the flags in the live file and says what changed. Full steps: `docs/catalogue/stock-update.md`. By hand:

Find the product's `slug`, then change that size's `"in_stock": true` to `"in_stock": false`. The page then shows "Out of stock" beside that size. Change it back to `true` when it's restocked. To take a whole product off the page, add `"hidden": true`.

Then commit, and upload as below. The change shows within five minutes.

## Publishing

Check the file is valid JSON, then upload it. Test first, then production:

```bash
python3 -m json.tool catalogue/catalogue.json > /dev/null && echo valid
aws s3 cp catalogue/catalogue.json s3://BUCKET/test/catalogue.json \
  --content-type application/json --cache-control max-age=300
aws s3 cp catalogue/catalogue.json s3://BUCKET/catalogue.json \
  --content-type application/json --cache-control max-age=300
```

Photos go under `test/images/` and `images/`, uploaded with `--content-type image/webp --cache-control max-age=86400`. If you replace a photo, give it a new file name so nobody sees the cached old one.
