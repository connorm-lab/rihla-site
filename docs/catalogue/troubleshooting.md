# Catalogue troubleshooting

## The page says "The catalogue couldn't be loaded"

Open the browser's developer tools (F12) and look at the **Console** and **Network** tabs, then find the cause below.

| What you see | Likely cause | Fix |
|---|---|---|
| Console: `CORS header 'Access-Control-Allow-Origin' missing` | This site's hostname isn't in the S3 CORS list, or the cache policy isn't applied | Add the origin to the bucket's CORS rules, check the distribution's default behaviour uses `rihla-catalogue-cors`, then invalidate `/*` |
| Network: `catalogue.json` is **403** | The bucket policy no longer allows the distribution, or the file doesn't exist at that path | Check the path with `aws s3 ls s3://<BUCKET>/test/`. S3 paths are case-sensitive |
| Network: **404** | The file wasn't uploaded to that path | Upload it. `test/` for previews, the root for production |
| Network: nothing is requested | `CATALOGUE_DOMAIN` is empty in `public/config.js`, so the page shows its fallback message | Set it |
| Console: JSON parse error | The uploaded file isn't valid JSON | Run `python3 -m json.tool catalogue/catalogue.json` and fix the line it reports |

## The page shows old data

CloudFront or the browser is serving an earlier copy.

1. Check what CloudFront is serving:
   ```bash
   curl -sS -D - https://<CLOUDFRONT_DOMAIN>/test/catalogue.json \
     -H "Origin: https://<A_SITE_ORIGIN>" | grep -i -E "^age|last-modified|cache-control|x-cache"
   ```
   If `last-modified` is older than your upload, CloudFront has the old file. If `cache-control` is missing, the file was uploaded without the header, so it is cached for 24 hours.
2. Invalidate the path (see [Updating the catalogue](updating.md#invalidating-the-cache)) and wait for it to complete.
3. Re-upload with `--cache-control "max-age=300"` so it doesn't happen again.
4. Hard-refresh, or use a private window, to bypass the browser's cache.

Each site that requests the file has its own cached copy, because `Origin` is in the cache key. The live site and the preview can therefore show different data until both caches expire.

## A size shows in stock when it should be out

First rule out the cache (above). Then check the JSON:

- `"in_stock": false` must be a bare `false`. The string `"false"` counts as in stock.
- The size must be on the right product and `size_ml`. A scent sold as a spray and a roller has one entry for each.
- Check the file in the bucket, not only your local copy:
  ```bash
  aws s3 cp s3://<BUCKET>/test/catalogue.json - | python3 -m json.tool | grep -B6 '"in_stock"' | head -40
  ```

## Photos are missing

- The photo's path in the JSON must match a file in the bucket under the same prefix (`images/` or `test/images/`).
- Upload photos before the JSON.
- A replaced photo shows the old one for up to a day if it kept the same file name. Rename it.

## curl works but the browser doesn't

`curl` without an `Origin` header gets no CORS header back, and that is normal. Always test with `-H "Origin: https://<A_SITE_ORIGIN>"`, using the same origin as the page you're loading.
