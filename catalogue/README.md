# Catalogue data

`catalogue.json` is the source copy of the product catalogue. The site does not serve it from here: it is uploaded to the catalogue S3 bucket and fetched through CloudFront by `/catalogue`. `public/config.js` picks the URL by hostname, so staging reads `test/catalogue.json` and production reads `catalogue.json`.

## Format

- `collections`: the sections of the page, in display order. `id` is what products refer to, `name` is the heading.
- `products`: one entry per fragrance.
  - `slug`: unique, lowercase, hyphens only.
  - `name`, `brand`, `notes`: shown as text.
  - `collection`: a collection `id`. Products with an unknown collection are not shown.
  - `photo` (optional): a path in the bucket, relative to the JSON file, such as `images/sultan-35ml.webp`. Photos are 600 × 800 portrait WebP, named `<slug>-<roller|35ml|50ml>.webp`.
  - `variants`: one per size and type.
    - `type`: `spray`, `roller` or `attar`.
    - `size_ml`: a number.
    - `price` (optional): whole Australian dollars. Leave it out to show no price for that variant.
    - `in_stock`: `true` or `false`.
  - `hidden` (optional): `true` keeps a product off the page, for drafts.

Products are listed by name within each collection.

## Marking a size out of stock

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

Photos go under `images/` for both environments, for example `test/images/` and `images/`, uploaded with `--cache-control max-age=86400`. Changes show within five minutes, because of the cache time.
