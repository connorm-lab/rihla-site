# Stock update workflow

Use this when stock changes: you're back from an event and some items have sold out, or something is back in. It takes about five minutes and doesn't need a pull request or a site deploy. Stock lives in the JSON file in the S3 bucket, so you edit that file and upload it.

**The one rule:** always start from the **live** file in the bucket, never from the copy in this repo. The repo copy can be out of date, and uploading it would undo your last stock changes.

## One-time setup

Open **CloudShell** (the terminal icon at the top of the AWS console) in `ap-southeast-2`, then fetch the helper script. It stays in CloudShell between sessions.

```bash
curl -fsSLO https://raw.githubusercontent.com/connorm-lab/rihla-site/main/catalogue/set_stock.py
```

If that fails, the script isn't on `main` yet. Use **Actions, Upload file** in CloudShell to send `catalogue/set_stock.py` from your computer instead.

## Mark items out of stock (after an event)

1. **Open CloudShell** and set the bucket name. You'll reuse it in every step.
   ```bash
   BUCKET=<BUCKET>
   ```
2. **Download the live file.**
   ```bash
   aws s3 cp "s3://$BUCKET/catalogue.json" live.json
   ```
3. **Find the items.** An item is written `slug:size`, where size is the ml. Search by part of the name:
   ```bash
   python3 set_stock.py live.json find musk
   ```
   This prints each match with its `slug:size` and whether it's in stock, for example `white-musk:6  White Musk (Al-Rehab) 6 ml roller  in stock`.
4. **Mark them out.** List as many as you like in one go:
   ```bash
   python3 set_stock.py live.json out white-musk:6 sabaya:50 selfie
   ```
   The script prints one line for each change (`OUT  White Musk (Al-Rehab) 6 ml roller`). Check those lines against what you sold. It stops with a message, without changing anything, if a slug or size doesn't exist. `selfie` has only one size, so the size can be left out. A scent with several sizes needs one, such as `sabaya:50`.
5. **Check the file is valid.**
   ```bash
   python3 -m json.tool live.json > /dev/null && echo valid
   ```
6. **Upload it.** The test copy first keeps the preview site in step, then production:
   ```bash
   aws s3 cp live.json "s3://$BUCKET/test/catalogue.json" --content-type application/json --cache-control "max-age=300"
   aws s3 cp live.json "s3://$BUCKET/catalogue.json"      --content-type application/json --cache-control "max-age=300"
   ```
   Don't leave out `--cache-control`. Without it, CloudFront keeps the old file for 24 hours.
7. **Check the site.** Within five minutes, reload `/catalogue` in a private window and look for "Out of stock" beside those sizes. To see it sooner, invalidate (step 8).
8. **Only if you can't wait five minutes:** clear CloudFront's copy.
   ```bash
   aws cloudfront create-invalidation --distribution-id <DISTRIBUTION_ID> --paths "/catalogue.json" "/test/catalogue.json"
   ```
9. **Tidy up** (optional). Remove the working file with `rm live.json`.

## Restock (items are back)

The same steps, with `in` instead of `out`:

```bash
aws s3 cp "s3://$BUCKET/catalogue.json" live.json
python3 set_stock.py live.json in white-musk:6 sabaya:50
python3 -m json.tool live.json > /dev/null && echo valid
aws s3 cp live.json "s3://$BUCKET/test/catalogue.json" --content-type application/json --cache-control "max-age=300"
aws s3 cp live.json "s3://$BUCKET/catalogue.json"      --content-type application/json --cache-control "max-age=300"
```

To see everything that is currently out of stock, so you know what to restock:

```bash
python3 set_stock.py live.json out-list
```

## Apply stock flags from another file

If you've set `in_stock` flags in a separate file, such as an edited `additions.json` for a new batch, copy them onto the live file with `copy-from`. It changes only the sizes that file lists (matched by slug, size and type), and leaves every other product alone.

```bash
BUCKET=<BUCKET>
aws s3 cp "s3://$BUCKET/test/catalogue.json" live.json        # use catalogue.json (no test/) for production
python3 set_stock.py live.json copy-from additions.json       # additions.json is your edited file, uploaded to CloudShell
python3 -m json.tool live.json > /dev/null && echo valid
aws s3 cp live.json "s3://$BUCKET/test/catalogue.json" --content-type application/json --cache-control "max-age=300"
```

It prints a line for each flag that changed, then a count such as `3 changed, 32 already matched, 0 not found`. Any size in your file that isn't in the live file is listed as `not in live.json`. For production, repeat with `s3://$BUCKET/catalogue.json` in both the download and the upload.

## Editing by hand instead

If you'd rather not use the script, `nano live.json` works. Press **Ctrl+W** to search for the product's name, change `"in_stock": true` to `false` (or back) on the right size, then **Ctrl+O**, **Enter** and **Ctrl+X** to save and leave. Use a bare `true` or `false`, without quotes. Then do steps 5 to 7.

## Undo a mistake

If you uploaded the wrong thing, roll back. The bucket keeps old versions of the file for 30 days.

1. In the S3 console, open `catalogue.json`, choose the **Versions** tab, and download the version from before your change.
2. Upload it again with the `aws s3 cp ... --cache-control` command from step 6, or run `aws s3 cp` against that file.

Or just run the stock update again with `in` for the items you marked out by mistake.

## Keeping the repo copy in step (occasionally)

`catalogue/catalogue.json` in this repo is a snapshot. The live file in the bucket is the real one. When you next change the repo, copy the live one over it first:

```bash
aws s3 cp "s3://$BUCKET/catalogue.json" live.json
```

Then download `live.json` from CloudShell (**Actions, Download file**), replace `catalogue/catalogue.json` with it, and commit. Adding new products doesn't depend on this, because `merge_catalogue.py` always starts from the live file (see [commands](commands.md#add-new-products-without-overwriting-stock)).

## Quick checks if something looks wrong

| Problem | Do this |
|---|---|
| The page still shows the old stock | Wait five minutes, use a private window, or invalidate (step 8). See [troubleshooting](troubleshooting.md#the-page-shows-old-data) |
| The script says "No product with slug" | Use `find` with part of the name to get the right slug |
| The script says a size is ambiguous | The scent has several sizes. Add the size, like `sabaya:50` |
| You marked the wrong item | Run the `in` command for it, or roll back (above) |
