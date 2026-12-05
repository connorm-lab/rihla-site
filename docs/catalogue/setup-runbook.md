# Catalogue setup runbook

The steps used to build the catalogue's AWS side from scratch, in order. Use it to rebuild the setup, or as the checklist when moving it to Terraform. Values are placeholders: `<BUCKET>`, `<DISTRIBUTION_ID>`, `<CLOUDFRONT_DOMAIN>`. Those, the account ID and the bucket policy are deliberately not recorded in this public repo.

Work in `ap-southeast-2` for S3. CloudFront is global.

## 1. S3 bucket

Console: **S3, Create bucket**.

| Setting | Value | Why |
|---|---|---|
| Name | `rihla-catalogue-<suffix>` | Bucket names are global, so add a suffix |
| Region | `ap-southeast-2` | Closest to Adelaide |
| Object Ownership | ACLs disabled | Access controlled by the bucket policy only |
| Block all public access | **On** | CloudFront reads the bucket, not the public |
| Versioning | **On** | Allows rollback of a bad upload |
| Tags | `Project = rihla` | Cost tracking and clean-up |
| Encryption | SSE-S3 (default) | Free |

Lifecycle rule `expire-old-versions`: permanently delete noncurrent versions after 30 days.

## 2. CloudFront distribution

Console: **CloudFront, Create distribution**.

1. Name `rihla-catalogue`. If offered a pricing plan, choose the flat-rate **Free** plan.
2. **Single website or app**, origin type **Amazon S3**, browse to the bucket.
3. **Use recommended origin settings**. This creates Origin Access Control and adds a bucket policy that lets only this distribution read the bucket.
4. Skip WAF, since the file is public, read-only data.
5. Create, wait for **Last modified** to change from *Deploying* to a date, and record `<CLOUDFRONT_DOMAIN>` (it ends in `.cloudfront.net`).

Check the bucket policy exists: **S3, bucket, Permissions, Bucket policy**. If it's empty, copy the policy from the distribution's origin settings. Don't commit the policy, because it contains the account ID.

## 3. CORS (the working setup)

The managed `SimpleCORS` response headers policy gave the header to `curl` but not to browsers, so CORS comes from S3 instead.

1. **S3, bucket, Permissions, Cross-origin resource sharing (CORS), Edit:**
   ```json
   [{"AllowedOrigins":["https://rihlafragrances.com.au","https://www.rihlafragrances.com.au","https://*.previews.rihlafragrances.com.au"],"AllowedMethods":["GET","HEAD"],"AllowedHeaders":[],"MaxAgeSeconds":3000}]
   ```
2. **CloudFront, Policies, Cache, Create cache policy** `rihla-catalogue-cors`:
   - TTL: minimum 1, default 86400, maximum 31536000
   - Headers: include `Origin` (it goes in the cache key and is forwarded to S3)
   - Compression: Gzip and Brotli
3. **Distribution, Behaviors, Default (\*), Edit:** cache policy `rihla-catalogue-cors`, viewer protocol policy *Redirect HTTP to HTTPS*, allowed methods *GET, HEAD*. `SimpleCORS` may stay as the response headers policy. A header from S3 takes priority.
4. Invalidate `/*` (see the [command reference](commands.md#invalidate-the-cache)).

## 4. Site configuration

Set `CATALOGUE_DOMAIN` in `public/config.js` to `<CLOUDFRONT_DOMAIN>`. Production reads `/catalogue.json` and everything else reads `/test/catalogue.json`.

## 5. First upload and check

Upload a test file and the photos (see the [command reference](commands.md)), then run the verification checks there: through CloudFront expect 200 with `access-control-allow-origin`, and straight from S3 expect 403.

## Problems met during the original setup

| Problem | Cause | Fix |
|---|---|---|
| Browser: *CORS header missing, status 200*, while `curl` showed the header | The `SimpleCORS` response headers policy wasn't applied to the browser's (HTTP/2) requests, and removing it made it fail again | Switched to S3 CORS plus the `rihla-catalogue-cors` cache policy with `Origin` in the cache key |
| Page kept showing old stock | CloudFront served an earlier copy of the JSON | Invalidate, and always upload with `--cache-control "max-age=300"` |
| A link around the logo covered the whole page header | The anchor wrapped a block-level image | Fixed in CSS: the anchor is now the logo's width only |
