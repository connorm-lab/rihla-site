# Catalogue architecture

The catalogue page (`/catalogue`) has no product data of its own. It loads a JSON file from AWS when the page opens and draws it in the browser.

```
Browser on rihlafragrances.com.au  (or a preview host)
   │  fetch  https://<CLOUDFRONT_DOMAIN>/catalogue.json
   ▼
CloudFront distribution        edge cache, HTTPS, per-origin cache key
   │  signed request (Origin Access Control)
   ▼
S3 bucket <BUCKET>             private; holds catalogue.json and images/
```

Everything is in `ap-southeast-2` (Sydney), except CloudFront, which has no region.

## The parts

| Part | What it does | Where it's defined |
|---|---|---|
| `public/catalogue.html`, `public/catalogue.js` | The page and the code that draws it | This repo |
| `public/config.js` | Picks the JSON URL by hostname (`catalogueUrl`) | This repo |
| `catalogue/catalogue.json` | The source copy of the data | This repo |
| S3 bucket | Stores the live JSON and photos. Public access is blocked | AWS console |
| CloudFront distribution | Serves the bucket over HTTPS and caches it | AWS console |
| S3 CORS rules | Tell browsers which sites may read the files | AWS console |
| Cache policy `rihla-catalogue-cors` | Keeps a separate cached copy per requesting site | AWS console |

The AWS parts are set up by hand. When the backend moves to Terraform they should move too.

## Test and production paths

One bucket serves both environments, separated by path:

| Environment | Site hostnames | JSON | Photos |
|---|---|---|---|
| Production | `rihlafragrances.com.au`, `www.rihlafragrances.com.au` | `/catalogue.json` | `/images/` |
| Test | previews and anything else | `/test/catalogue.json` | `/test/images/` |

`config.js` builds both URLs from `CATALOGUE_DOMAIN`. The page shows one tab per group: Sprays and Rollers for products without a collection, then one tab for each collection in the JSON (for example a second brand's ranges). Photo paths in the JSON are relative to the JSON file, so the same file works in both places as long as the images are uploaded to both.

## Why it is built this way

- **Private bucket plus CloudFront:** the bucket can't be read or listed directly. Only the distribution can read it, through Origin Access Control. A mistaken upload can't expose anything else.
- **Static JSON, not an API:** about 50 products change rarely, so there is no server to run, patch or pay for.
- **No secrets involved:** the catalogue is public data. The CloudFront domain is visible in the page source, like the enquiry form's Function URL.
- **Short cache on the JSON:** `max-age=300`, so edits show within five minutes. Photos use `max-age=86400`, because they rarely change and are given a new file name when they do.

## CORS

The page is on `rihlafragrances.com.au` but the data comes from `*.cloudfront.net`, so browsers require a CORS header on the response. This is set up in two places:

1. **S3 bucket, Permissions, Cross-origin resource sharing (CORS):**
   ```json
   [{"AllowedOrigins":["https://rihlafragrances.com.au","https://www.rihlafragrances.com.au","https://*.previews.rihlafragrances.com.au"],"AllowedMethods":["GET","HEAD"],"AllowedHeaders":[],"MaxAgeSeconds":3000}]
   ```
   S3 returns `Access-Control-Allow-Origin` only when the request's `Origin` matches this list.
2. **CloudFront cache policy `rihla-catalogue-cors`** on the default behaviour, with the `Origin` header in the cache key. S3's answer differs by origin, so CloudFront must cache and forward per origin. Without this, CloudFront can serve one site's cached answer (with or without the header) to another.

The managed `SimpleCORS` response headers policy was tried first and was unreliable in browsers, so S3 provides the header.

### When a new domain is added

Add the new origin to the S3 CORS list, using the exact scheme and host, with no path and no trailing slash. This includes:

- a new custom domain or subdomain for the site
- `http://localhost:8787` (or whichever port) if you test locally with `npx wrangler dev`

Then invalidate the cache (see [Updating the catalogue](updating.md#invalidating-the-cache)). Nothing else changes, and the cache policy already handles any origin.
