# Updating the catalogue

For the field-by-field data format, see [`catalogue/README.md`](../../catalogue/README.md). Replace `<BUCKET>` with the bucket's name and run commands in AWS CloudShell in `ap-southeast-2`, or any terminal signed in to the account.

## Cheat sheet: change stock

For the full step-by-step workflow, including the helper script that flips the flags for you, see [Stock update workflow](stock-update.md). The short version:

1. Open `catalogue/catalogue.json`. Find the product by its `slug` and the size by `size_ml`.
2. Change `"in_stock": true` to `false`, or back. Use `true` and `false` without quotes.
3. Check the file is valid, then upload:
   ```bash
   python3 -m json.tool catalogue/catalogue.json > /dev/null && echo valid
   aws s3 cp catalogue/catalogue.json s3://<BUCKET>/test/catalogue.json --content-type application/json --cache-control "max-age=300"
   ```
4. Check the preview site. Then upload the same file to production:
   ```bash
   aws s3 cp catalogue/catalogue.json s3://<BUCKET>/catalogue.json --content-type application/json --cache-control "max-age=300"
   ```
5. Wait up to five minutes. Commit the change, so the repo copy matches what's live.

**Always include `--cache-control`.** Without it, CloudFront falls back to a 24 hour cache, and the old data can stay on the site for a day. The S3 console's upload and edit pages don't set the header, so a file uploaded or edited there loses it. Use the CLI, or invalidate afterwards (below).

## Adding a product or size

1. Add the product, or a new entry under its `variants`, in `catalogue/catalogue.json`. Copy an existing one so the field names match.
2. Add its photo (next section) and set the variant's `photo` to `images/<slug>-<roller|35ml|50ml>.webp`.
3. Upload the photo, then the JSON, to `test/`, check the preview, then repeat for production.

Upload photos before the JSON, so the page never points at a photo that doesn't exist yet.

## Adding photos

- **Shape:** 600 × 800 pixels, portrait (3:4), WebP, quality about 80. This is about 30 KB per photo. Crop to the centre, without stretching. `python3 catalogue/convert_photos.py originals/ images/` does this (see the [command reference](commands.md)).
- **Name:** `<slug>-<roller|35ml|50ml>.webp`, for example `sabaya-50ml.webp`.
- **Replacing a photo:** give the new file a new name, such as `sabaya-50ml-2.webp`, and point the JSON at it. Browsers and CloudFront cache photos for a day, so overwriting the same name leaves the old one showing.
- Don't commit photos to this repo. The bucket holds them. Keep only the WebP files, and delete the originals once converted.

Upload photos with:
```bash
aws s3 sync images s3://<BUCKET>/test/images --content-type image/webp --cache-control "max-age=86400"
aws s3 sync images s3://<BUCKET>/images      --content-type image/webp --cache-control "max-age=86400"
```
Run the first command, check the preview, then run the second.

## Invalidating the cache

An invalidation tells CloudFront to drop its stored copies, so the next visitor gets the current file. Use it when data is wrong and you can't wait for the cache to expire:

```bash
aws cloudfront create-invalidation --distribution-id <DISTRIBUTION_ID> --paths "/catalogue.json" "/test/catalogue.json"
```

- Use `"/*"` to clear everything, such as after a CORS change.
- Find `<DISTRIBUTION_ID>` in the CloudFront console. It isn't recorded in this repo.
- It takes a minute or two. Wait for the status to show **Completed**.
- The first 1,000 invalidation paths each month are free, and `"/*"` counts as one.
- It clears CloudFront only. Your browser has its own cache, so hard-refresh or use a private window.

## Rolling back a bad upload

The bucket has versioning on. In the S3 console, open the object, choose **Versions**, download the previous version and upload it again with the command above. Old versions are deleted after 30 days.
