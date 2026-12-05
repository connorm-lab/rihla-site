# CLAUDE.md

Website for Rihla Fragrances (https://rihlafragrances.com.au): a static site on a Cloudflare Worker, with one AWS Lambda behind the enquiry form. See `README.md` for architecture and troubleshooting, and `Environments.md` for per-environment settings.

## Layout

- `public/`: everything the Worker serves. Plain HTML, CSS and JS with no build step and no package manager.
- `backend/lambda_function.py`: the enquiry Lambda (Python 3.14, `ap-southeast-2`). Standard library and `boto3` only.
- `catalogue/`: source `catalogue.json` and its format. It is uploaded to S3 by hand, not served from the repo.
- `docs/`: operations docs. Use placeholders such as `<BUCKET>` and `<DISTRIBUTION_ID>`; never the real distribution ID, bucket policy or account ID.
- `wrangler.jsonc`: Worker config.

## Git and deployment

- `main` is production: every push to it deploys the live site. Never commit or push directly to `main`.
- Work on a short-lived `staging` branch created from an up-to-date `main`, check the Cloudflare preview, then merge by pull request. The branch is deleted after merging.
- Merging does **not** deploy the Lambda. It is pasted into the console by hand: `rihla-enquiry-function-t` first, then `rihla-enquiry-function-p`. Say so whenever the Lambda changes.

## Site

- `public/config.js` picks the Function URL and Turnstile site key by hostname. Do not hardcode either in a page.
- `public/_redirects` keeps old Shopify URLs redirecting to the homepage.

## Lambda rules

- Save the enquiry to DynamoDB before any notification or email. Once it is saved, later failures are logged and the customer still sees success.
- Turnstile verification runs before anything that costs money.
- The customer confirmation is a fixed template. The only user input it may echo is the sanitised first name.
- Do not add CORS headers in code; the Function URL sets them.
- Do not log customer names, email addresses or messages.
- A CloudWatch metric filter matches the text `ERROR Notification failed`. Changing that string breaks the alarm.

## Testing

There is no test suite. Check site changes on the staging preview, and Lambda changes on the test function with a real enquiry.

## Secrets

**This repo is public.** Anything committed, including history and commit messages, is visible to anyone.

Never commit `TURNSTILE_SECRET`, AWS credentials, AWS account IDs or full ARNs (record only the resource name), or customer data. The Turnstile site key and Function URLs are public by design.
