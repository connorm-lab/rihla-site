# Catalogue command reference

Every operation used to build and run the catalogue, with its commands. Replace `<BUCKET>`, `<DISTRIBUTION_ID>` and `<CLOUDFRONT_DOMAIN>`; the real values aren't kept in this public repo. Add new operations to this file as they come up, under the right heading.

AWS commands run in **CloudShell** (the terminal icon in the AWS console header), in `ap-southeast-2`. It is already signed in as you.

## Convert photos to WebP

Done on a computer or sandbox with Python and Pillow. Name each photo `Scent Name.jpg` (a 6 ml roller), `Scent Name 35ml.jpg` or `Scent Name 50ml.jpg`.

```bash
pip install pillow
python3 catalogue/convert_photos.py originals/ images/
```

Output is `<slug>-<roller|35ml|50ml>.webp`, 600 × 800 portrait, quality 80. Check the file names, then delete the originals so they don't take up space. Keep only the WebP files.

## Change stock with the helper script

Full workflow: [stock-update.md](stock-update.md). The commands:

```bash
curl -fsSLO https://raw.githubusercontent.com/connorm-lab/rihla-site/main/catalogue/set_stock.py   # once
aws s3 cp "s3://$BUCKET/catalogue.json" live.json
python3 set_stock.py live.json find musk                       # list matches with their slug:size
python3 set_stock.py live.json out white-musk:6 sabaya:50      # mark out of stock
python3 set_stock.py live.json in  white-musk:6                # mark back in stock
python3 set_stock.py live.json out-list                        # everything currently out
python3 set_stock.py live.json copy-from additions.json        # copy in_stock flags from another file, only for sizes it lists
aws s3 cp live.json "s3://$BUCKET/test/catalogue.json" --content-type application/json --cache-control "max-age=300"
aws s3 cp live.json "s3://$BUCKET/catalogue.json"      --content-type application/json --cache-control "max-age=300"
```

## Add new products without overwriting stock

Stock flags are edited in the bucket copy, so the repo copy can fall behind. To add products safely, merge them into the live file instead of replacing it. In CloudShell, with the zip unpacked (it holds `additions.json`, `images/` and `merge_catalogue.py`):

```bash
BUCKET=<BUCKET>
aws s3 cp "s3://$BUCKET/test/catalogue.json" live.json          # the current file, with current stock
python3 merge_catalogue.py live.json additions.json merged.json # keeps every existing in_stock value
python3 -m json.tool merged.json > /dev/null && echo valid
aws s3 sync images "s3://$BUCKET/test/images" --content-type image/webp --cache-control "max-age=86400"
aws s3 cp merged.json "s3://$BUCKET/test/catalogue.json" --content-type application/json --cache-control "max-age=300"
```

Check the preview, then repeat the `sync` and `cp` against the production paths (`s3://$BUCKET/images` and `s3://$BUCKET/catalogue.json`), merging against `s3://$BUCKET/catalogue.json` for production.

To keep the repo in step afterwards, download the live file over `catalogue/catalogue.json` and commit it.

## Upload photos and JSON

From CloudShell, use **Actions, Upload file** to send a zip, then:

```bash
BUCKET=<BUCKET>
unzip -o catalogue-batch.zip -d batch && cd batch

# Photos first, then the JSON that refers to them. Test first.
aws s3 sync images "s3://$BUCKET/test/images" --content-type image/webp --cache-control "max-age=86400"
aws s3 cp catalogue.json "s3://$BUCKET/test/catalogue.json" --content-type application/json --cache-control "max-age=300"
```

After checking the preview, repeat for production:

```bash
aws s3 sync images "s3://$BUCKET/images" --content-type image/webp --cache-control "max-age=86400"
aws s3 cp catalogue.json "s3://$BUCKET/catalogue.json" --content-type application/json --cache-control "max-age=300"
```

`sync` uploads only new or changed files. Never leave out `--cache-control`: without it, CloudFront caches the file for 24 hours.

A one-off test file used while setting up:

```bash
echo '{"products":[{"slug":"test","name":"Test Oud","brand":"Test","variants":[{"type":"spray","size_ml":100,"price":1,"in_stock":true}]}]}' > catalogue.json
aws s3 cp catalogue.json "s3://$BUCKET/test/catalogue.json" --content-type application/json --cache-control "max-age=300"
```

## Validate the JSON before uploading

```bash
python3 -m json.tool catalogue/catalogue.json > /dev/null && echo valid
```

## List and download from the bucket

```bash
aws s3 ls "s3://$BUCKET/test/"
aws s3 ls "s3://$BUCKET/test/images/" | wc -l           # count uploaded photos
aws s3 cp "s3://$BUCKET/test/catalogue.json" -           # print the live file
```

## Invalidate the cache

```bash
aws cloudfront create-invalidation --distribution-id <DISTRIBUTION_ID> \
  --paths "/catalogue.json" "/test/catalogue.json"
aws cloudfront create-invalidation --distribution-id <DISTRIBUTION_ID> --paths "/*"   # everything
```

Wait until the status is **Completed** in the CloudFront console, under Invalidations.

## Clean up CloudShell

CloudShell keeps files between sessions (1 GB). After an upload, remove the working folders:

```bash
cd ~
rm -rf batch catalogue-batch*.zip
```

## Diagnose with curl

Always send an `Origin` header, using the origin of the page being tested. Without one, S3 returns no CORS header, and that is normal.

```bash
O="https://<A_SITE_ORIGIN>"
U="https://<CLOUDFRONT_DOMAIN>/test/catalogue.json"

# Headers as CloudFront serves them
curl -sS -D - -o /dev/null "$U" -H "Origin: $O"

# The lines that matter: CORS, caching, which edge answered
curl -sS -D - -o /dev/null "$U" -H "Origin: $O" | grep -i -E "^HTTP|access-control|^age|x-cache|last-modified|cache-control|x-amz-cf-pop"

# Does the HTTP version matter? (This split was used to rule out edge differences)
curl -sS --http1.1 -D - -o /dev/null "$U" -H "Origin: $O" | grep -i -E "^HTTP|access-control"
curl -sS --http2   -D - -o /dev/null "$U" -H "Origin: $O" | grep -i -E "^HTTP|access-control"

# Browser-like request, including compression
curl -sS -D - -o /dev/null "$U" -H "Origin: $O" -H "Accept-Encoding: gzip, deflate, br, zstd"

# The bucket must refuse direct requests: expect 403
curl -sS -o /dev/null -w "%{http_code}\n" "https://<BUCKET>.s3.ap-southeast-2.amazonaws.com/test/catalogue.json"
```

On Windows PowerShell use `curl.exe`, because plain `curl` is an alias for another command. Use `-o NUL` instead of `-o /dev/null`.

What to look for:

- `access-control-allow-origin` present: CORS is working for that origin.
- `x-cache: Hit from cloudfront` and an `age`: it came from the cache. `Miss` means it was fetched from S3.
- `last-modified` older than your upload: CloudFront has the old file, so invalidate.
- `cache-control` missing: the file was uploaded without the header.

In the browser, open **DevTools, Network**, tick **Disable cache**, reload, click `catalogue.json`, and read its **Response Headers**.

## Create the IAM user for the stock admin app

The stock admin app (its own Worker on an admin subdomain) reads and writes the catalogue with an access key. The key belongs to an IAM user that can do only these things:

- read and write `catalogue.json` and `test/catalogue.json`
- read and write photos under `images/` and `test/images/`
- invalidate this one CloudFront distribution, so a change shows on the site straight away

It cannot list, delete or touch anything else in the bucket or the account. The policy is attached directly to the user (an inline policy), because accounts on AWS's newer sign-up experience can't use IAM groups. That account type allows IAM users for programmatic access only, with no console sign-in, which is all the app needs.

In CloudShell:

```bash
BUCKET=<BUCKET>
CF_DOMAIN=<CLOUDFRONT_DOMAIN>
USER_NAME=rihla-stock-admin

# Look up the account ID and distribution ID instead of typing them
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
DIST_ID=$(aws cloudfront list-distributions \
  --query "DistributionList.Items[?DomainName=='$CF_DOMAIN'].Id" --output text)
echo "account=$ACCOUNT_ID distribution=$DIST_ID"   # both must be filled in

cat > stock-admin-policy.json <<POLICY
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadWriteCatalogueAndPhotos",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": [
        "arn:aws:s3:::$BUCKET/catalogue.json",
        "arn:aws:s3:::$BUCKET/test/catalogue.json",
        "arn:aws:s3:::$BUCKET/images/*",
        "arn:aws:s3:::$BUCKET/test/images/*"
      ]
    },
    {
      "Sid": "InvalidateCatalogueCache",
      "Effect": "Allow",
      "Action": ["cloudfront:CreateInvalidation", "cloudfront:GetInvalidation"],
      "Resource": "arn:aws:cloudfront::$ACCOUNT_ID:distribution/$DIST_ID"
    }
  ]
}
POLICY
python3 -m json.tool stock-admin-policy.json > /dev/null && echo valid

aws iam create-user --user-name "$USER_NAME"
aws iam put-user-policy --user-name "$USER_NAME" \
  --policy-name catalogue-read-write --policy-document file://stock-admin-policy.json
aws iam create-access-key --user-name "$USER_NAME"
rm stock-admin-policy.json
```

`create-access-key` prints the `AccessKeyId` and `SecretAccessKey`. The secret is shown only this once: save both in a password manager. They go into the Worker as secrets (`wrangler secret put`), never into a repository or a chat.

### Check the key can do only what it should

This runs in a subshell, so the key is forgotten when it ends. `read -s` keeps the secret off the screen and out of the shell history.

```bash
(
  read -p  "Access key ID: " AWS_ACCESS_KEY_ID
  read -sp "Secret access key: " AWS_SECRET_ACCESS_KEY; echo
  export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY
  unset AWS_SESSION_TOKEN
  aws sts get-caller-identity --query Arn --output text                 # expect .../user/rihla-stock-admin
  aws s3 cp "s3://$BUCKET/test/catalogue.json" - | head -c 120; echo    # expect the start of the JSON
  aws s3 ls "s3://$BUCKET/"                                            # expect AccessDenied
  echo test | aws s3 cp - "s3://$BUCKET/not-allowed.txt"               # expect AccessDenied
)
```

A new IAM user's permissions can take a few seconds to apply, so retry once if the first read is denied. Without `s3:ListBucket`, reading a key that doesn't exist also returns AccessDenied rather than NoSuchKey.

### Rotate or remove the key

```bash
aws iam list-access-keys --user-name rihla-stock-admin
aws iam create-access-key --user-name rihla-stock-admin                # new key; update the Worker secrets
aws iam update-access-key --user-name rihla-stock-admin --access-key-id <OLD_KEY_ID> --status Inactive
aws iam delete-access-key --user-name rihla-stock-admin --access-key-id <OLD_KEY_ID>   # once the app works on the new key

# Remove the user entirely
aws iam delete-user-policy --user-name rihla-stock-admin --policy-name catalogue-read-write
aws iam delete-user --user-name rihla-stock-admin                      # after deleting its access keys
```

## Branch and pull request workflow

`main` is production, and every push to it deploys the live site. Never commit to `main` directly.

```bash
git fetch origin
git checkout -b staging origin/main      # short-lived branch from an up-to-date main
# ...edit catalogue/, public/, docs/...
git add -A && git diff --cached --stat   # check what is about to be committed
git commit -m "Describe the change"
git push -u origin staging
```

Cloudflare builds a preview for the branch, with the hostname `<branch>.previews.rihlafragrances.com.au` style URLs listed on the pull request. Check `/catalogue` there. It reads `test/catalogue.json`. Then open a pull request from the branch into `main`, merge it, and delete the branch.

Merging changes the site only. The data in S3 is uploaded separately, so upload to the **production** paths before or when merging a change that needs new data.

## Things that are not in this repo

The account ID, distribution ID and bucket policy are kept out. Look them up in the AWS console when needed. Never commit them, or credentials, to this repository.
