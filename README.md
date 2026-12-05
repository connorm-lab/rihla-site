# Rihla Fragrances website

The website for Rihla Fragrances, a small Adelaide business offering Arabic and Middle Eastern perfumes. It is a static HTML site hosted as a Cloudflare Worker, with a small AWS serverless backend that handles the enquiry form.

- **Live site:** https://rihlafragrances.com.au
- **Staging:** the `workers.dev` preview URL that Cloudflare builds for the `staging` branch
- **Environment settings and variable reference:** [`Environments.md`](Environments.md)

_Last updated: 2026-12-04_

---

## How it fits together

```
Visitor
   |
   v
Cloudflare Worker (static HTML, CSS, JS)  <-- GitHub repo (main = production)
   |
   |  contact form (POST, JSON)
   v
AWS Lambda Function URL  (Python 3.14, ap-southeast-2)
   |-- Cloudflare Turnstile ...... is this a human?
   |-- SES Email Validation ...... does the address look deliverable?
   |-- DynamoDB .................. stores every enquiry
   |-- SNS ....................... emails the enquiry to the business inbox
   '-- SES ....................... sends the customer a confirmation (best effort)
```

- **Domain:** registered at VentraIP, DNS managed at Cloudflare.
- **Hosting:** Cloudflare Worker serving static assets, deployed automatically from this repo.
- **Backend:** AWS (Lambda, DynamoDB, SNS, SES, CloudWatch), region `ap-southeast-2` (Sydney).

## Repository layout

```
.
├── public/                  Everything the Worker serves
│   ├── index.html           Home page
│   ├── contact.html         Enquiry form
│   ├── events.html          Events
│   ├── how-to-order.html    How to order
│   ├── catalogue.html, catalogue.js   Product catalogue, drawn from JSON in S3
│   ├── 404.html             Not-found page
│   ├── style.css            All site styles (including the form)
│   ├── config.js            Chooses test or production form settings by hostname
│   ├── logo.png, favicon.png
│   ├── _redirects           Cloudflare redirect rules
│   ├── robots.txt
│   └── sitemap.xml
├── catalogue/               Source JSON, data format and photo converter for the product catalogue
├── docs/                    Operations docs (catalogue architecture, updating, commands, setup, troubleshooting)
├── backend/
│   └── lambda_function.py   Source of truth for the enquiry Lambda
├── wrangler.jsonc           Cloudflare Worker config (serves ./public, 404 handling)
├── Environments.md          Variables, resources and DNS records per environment
└── README.md
```

## Working on the site

`main` is production. Every push to `main` deploys to the live site. Work happens on a short-lived `staging` branch, which Cloudflare builds as a preview.

```bash
git switch main
git pull
git switch -c staging
git push -u origin staging       # Cloudflare builds a preview URL
# ...make changes, commit, push, test on the preview URL...
# open a pull request staging -> main, merge it, then clean up:
git switch main
git pull
git branch -d staging
git push origin --delete staging
git fetch --prune
```

Preview builds need "Enable Preview Builds" ticked in the Worker's build settings (Settings, Build, Branch control).

### Test and production settings come from `config.js`

The page picks its settings by hostname, so the same code runs everywhere:

| Where the page is served | Function URL | Turnstile site key |
|---|---|---|
| `rihlafragrances.com.au`, `www.rihlafragrances.com.au` | production function | real site key |
| anything else (previews, localhost) | test function | Cloudflare's always-pass test key |

Nothing needs swapping when merging. Both sets of values live in `config.js`. If the domain ever changes, update the `isProd` hostname list or production visitors will get the test settings.

## The enquiry form

When someone submits the form on `/contact`:

1. The browser posts JSON to the Lambda Function URL.
2. **Checks that run first:** payload size limit (5 KB), JSON and field validation, a hidden honeypot field, then Cloudflare Turnstile verification.
3. **Email check (only if confirmations are on):** SES Email Validation returns a HIGH, MEDIUM or LOW verdict for the address. This never blocks the enquiry.
4. **The enquiry is saved** to DynamoDB (with the verdict as `emailCheck`) and **a notification is sent** through SNS to the business inbox, including the verdict.
5. **A confirmation email** goes to the customer only if confirmations are on and the verdict is HIGH or MEDIUM. This step is best effort: a failure is logged and the customer still sees success, because the enquiry is already saved.

Why it works this way:

- An enquiry is never lost because of an email problem. Saving and notifying come before anything customer-facing.
- The confirmation is a **fixed template**. It only echoes a sanitised first name (letters in any alphabet; titles like "Mr" are skipped), never the message or fragrance field, so the form can't be used to send a stranger's text or links from this domain.
- SES Email Validation costs roughly 1 cent per address, so it runs after Turnstile and only when confirmations are enabled.

The Lambda source is `backend/lambda_function.py`, and the repo copy is the source of truth. At the moment it is deployed by pasting it into the Lambda console and clicking **Deploy** (test function first, then production). Edit the repo copy, not the console, so the two don't drift. Terraform is on the roadmap.

## Email setup (SES)

| Item | Value |
|---|---|
| Verified identity | `notify.rihlafragrances.com.au` (Easy DKIM) |
| Custom MAIL FROM | `mail.notify.rihlafragrances.com.au` |
| From address | `Rihla Fragrances <enquiries@notify.rihlafragrances.com.au>` |
| Reply-To | `hello@rihlafragrances.com.au` (a real inbox; `enquiries@notify...` has none) |
| Bounces and complaints | SNS topic, delivered to the bounces mailbox |
| Suppression list | Account-level list enabled for bounces and complaints |

A subdomain is used for automated mail so any reputation problem stays away from the main domain that business email uses. Authentication (SPF, DKIM, DMARC) passes in test messages. A brand-new domain may still land in junk at first; replies and real engagement build reputation over time.

DNS records for this live in Cloudflare and are listed in [`Environments.md`](Environments.md). The DKIM CNAMEs must be **DNS only** (grey cloud), not proxied.

## Monitoring

CloudWatch alarms on the production function (plus the notification-failure alarm on test) notify an ops SNS topic (separate from enquiry notifications):

- Lambda `Errors` at 1 or more in 5 minutes
- Notification failures: the function catches SNS errors (the enquiry is already saved) and logs a line starting `ERROR Notification failed`. These don't count as Lambda `Errors`, so a CloudWatch metric filter on that text has its own alarm, on both test and production
- Function URL 5xx responses at 1 or more in 5 minutes
- `Invocations` spike (possible spam or abuse)
- `Throttles` (relevant only if reserved concurrency is set)

Also worth watching: SES bounce and complaint rates, and the `emailCheck` values in DynamoDB.

## Common tasks

| Task | How |
|---|---|
| Turn customer confirmations on or off | Set `SEND_CONFIRMATION` to `true` or `false` on the Lambda (Configuration, Environment variables). No deploy needed. |
| Change the confirmation wording | Edit `send_confirmation` in `backend/lambda_function.py`, paste into the Lambda, Deploy. |
| Allow a new website origin | Lambda, Configuration, Function URL, Edit, add it to CORS **Allow origin**. Don't also add CORS headers in the code; duplicates make browsers reject the response. |
| Rotate the Turnstile secret | Create or roll the secret in the Cloudflare Turnstile dashboard, then update `TURNSTILE_SECRET` on the Lambda. |
| Mark items out of stock or back in | See [docs/catalogue/stock-update.md](docs/catalogue/stock-update.md). |
| Change prices, photos or add products | See [docs/catalogue/updating.md](docs/catalogue/updating.md). Upload with `--cache-control "max-age=300"`. |
| Read enquiries | DynamoDB console, the table, Explore table items. |
| See why something failed | Lambda, Monitor, View CloudWatch logs. |
| Check if an address was suppressed | SES, Configuration, Suppression list. |
| Look up a sent confirmation | SES Virtual Deliverability Manager, Messages (needs VDM enabled). |

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Form says "something went wrong", browser console shows a CORS error | The page's origin isn't in the Function URL's allowed origins |
| `403` from the function | Turnstile mismatch: real site key with the dummy secret, or the reverse. Keep the pair matched per environment |
| Turnstile shows "invalid site key" | `data-sitekey`/`sitekey` is a placeholder, a typo, or the secret key was pasted by mistake |
| `502` from the function | Turnstile verification couldn't be reached, or the function crashed. Check the logs |
| `Runtime.ImportModuleError` | The deployed code imports a package that isn't available. The current code needs only the standard library and `boto3` |
| Enquiry saved but no confirmation | `SEND_CONFIRMATION` is `false`, the verdict was LOW, or SES rejected the send. See the `Confirmation email failed` log line |
| Enquiry in DynamoDB but no notification email | SNS publish failed. Search the logs for `ERROR Notification failed`; the line includes the enquiry id |
| Confirmation lands in junk | Check `Authentication-Results` in the message headers. If SPF, DKIM and DMARC pass, it is a reputation issue, not a setup fault |
| Browser shows `static.cloudflareinsights.com` blocked | Unrelated to the form. It is Cloudflare's analytics script being blocked by the browser |

## Secrets and what is public

- **Public by design:** the Turnstile site key and the Lambda Function URL (both appear in page source). Protection comes from Turnstile, validation, size limits and the honeypot, not from hiding the URL.
- **Secret:** the production `TURNSTILE_SECRET`. It lives only in the Lambda environment variable and a password manager. **Never commit it.**
- AWS credentials never belong in this repo. When Terraform is added, ignore `*.tfstate`, `*.tfstate.*`, `.terraform/` and any `*.tfvars` containing secrets.

## Roadmap

1. Rebuild the backend in Terraform with a least-privilege execution role (backlog)
2. Backups for the enquiries table
3. Catalogue data in S3 behind CloudFront (done; see [docs](docs/README.md)). A DynamoDB-backed version could follow if stock needs to change often
4. Private admin page for viewing and marking enquiries
5. AI-drafted replies for review (never sent automatically)

## Costs

At current volume the AWS side costs cents per month, mostly SES sending and email validation. Lambda, DynamoDB, SNS and CloudWatch alarms stay within free allowances. Budget alerts are set on the AWS account.