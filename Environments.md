# Environments

Reference for everything that differs between **test (staging)** and **production**. This file is committed to the repo, so it contains **no secrets**. Real secrets live in the Lambda environment variables and in the password manager.

_Last updated: 2026-12-04. Items marked `TODO` need the real value filling in._

## Overview

| | Test (staging) | Production |
|---|---|---|
| Site | `workers.dev` preview URL of the `staging` branch | https://rihlafragrances.com.au (and `www`) |
| Git branch | `staging` (short-lived) | `main` |
| Lambda function | `rihla-enquiry-function-t` | `rihla-enquiry-function-p` |
| Turnstile | Cloudflare dummy keys (always pass) | Real widget, Managed mode |
| Customer confirmation emails | On, for testing to verified or own addresses | On, after the first live check |

AWS region for everything: `ap-southeast-2` (Sydney).

## Site settings (`config.js`)

The page chooses by hostname. Both sets of values are committed, so nothing is swapped at merge time.

| Setting | Test | Production |
|---|---|---|
| `enquiryUrl` | `https://g6giq2u7e72r4c7g7p5pyqzkoq0uvfie.lambda-url.ap-southeast-2.on.aws/` | `https://ejm2jkeurmikzjljplfrjcbbeu0vbjig.lambda-url.ap-southeast-2.on.aws/` |
| `turnstileSiteKey` | `1x00000000000000000000AA` | `0x4AAAAAAGa9WYcCMc6py21c` |
| Hostnames treated as production | n/a | `rihlafragrances.com.au`, `www.rihlafragrances.com.au` |

The site key and Function URL are public. They are visible in page source.

### Catalogue

| Setting | Test | Production |
|---|---|---|
| `catalogueUrl` | `https://dh9tdd43u746j.cloudfront.net/test/catalogue.json` | `https://dh9tdd43u746j.cloudfront.net/catalogue.json` |

Both read the same S3 bucket through the same CloudFront distribution. The CloudFront domain is public. The distribution ID, bucket policy and account details are not recorded here. See [docs/catalogue/architecture.md](docs/catalogue/architecture.md).

## Cloudflare Turnstile

| | Test | Production |
|---|---|---|
| Site key (in the page) | `1x00000000000000000000AA` (always passes, visible widget) | real key from the widget |
| Secret (on the Lambda) | `1x0000000000000000000000000000000AA` (matching dummy) | real secret, password manager only |
| Widget hostnames | not needed for dummy keys | `rihlafragrances.com.au` (and `www` if used) |
| Mode | n/a | Managed |

Keep the pair matched per environment. A dummy site key with the real secret fails, and the reverse also fails.

## Lambda configuration

Runtime Python 3.14 · timeout 15 s · memory 128 MB · no layers (standard library and `boto3` only) · execution role created by IAM Role Manager (broad; a least-privilege role is a Terraform backlog item).

### Environment variables

| Variable | Test | Production | Notes |
|---|---|---|---|
| `TABLE_NAME` | `TODO` | `TODO` | DynamoDB table for this environment |
| `TABLE_KEY` | `rihla-enquiries-key-t` | `TODO` | The table's **partition key attribute name**. Check each table; a mismatch makes every write fail |
| `TOPIC_ARN` | `TODO` | `TODO` | SNS topic that emails the business inbox |
| `TURNSTILE_SECRET` | dummy secret above | **real secret** | Secret. Never commit |
| `SES_SENDER` | `Rihla Fragrances <enquiries@notify.rihlafragrances.com.au>` | same | Must be on the verified identity |
| `REPLY_TO` | `hello@rihlafragrances.com.au` | same | Must be a mailbox that is actually read |
| `SEND_CONFIRMATION` | `true` | `false` at first, then `true` after the first live check | Also controls whether SES Email Validation (paid per call) runs |
| `NOTIFY_SUBJECT` | `Test: New Rihla enquiry` | `New Rihla enquiry` | Subject of the SNS email |
| `SES_REGION` | optional | optional | Defaults to the function's Region |

### Function URL

| | Test | Production |
|---|---|---|
| Auth type | `NONE` | `NONE` |
| Allowed origins | the `workers.dev` preview origin(s), no trailing slash | `https://rihlafragrances.com.au`, `https://www.rihlafragrances.com.au` |
| Allowed methods | `POST` | `POST` |
| Allowed headers | `content-type` | `content-type` |

CORS is configured **only** on the Function URL. The code deliberately sets no CORS headers, because duplicates make browsers reject the response.

## DynamoDB

| | Test | Production |
|---|---|---|
| Table | `TODO` | `TODO` |
| Partition key | `rihla-enquiries-key-t` (String) | `TODO` (String) |
| Capacity | On-demand | On-demand |

Item attributes written by the function: the partition key, `createdAt` (epoch seconds), `name`, `email`, `message`, `fragrance`, `emailCheck` (`HIGH`, `MEDIUM`, `LOW`, `UNKNOWN`, `ERROR` or `SKIPPED`).

## SES and email DNS

| Item | Value |
|---|---|
| Verified identity | `notify.rihlafragrances.com.au` (Easy DKIM) |
| Custom MAIL FROM | `mail.notify.rihlafragrances.com.au`, fallback set to use the default MAIL FROM |
| Account status | Production access granted (out of the sandbox) |
| Suppression list | Account-level, bounces and complaints |
| Bounce and complaint notifications | SNS topic subscribed by the bounces mailbox |

DNS records (all in Cloudflare; copy exact values from the SES console):

| Purpose | Type | Name | Notes |
|---|---|---|---|
| DKIM (3 records) | CNAME | `<token>._domainkey.notify` | **DNS only**, not proxied |
| MAIL FROM | MX | `mail.notify` | Points to SES's feedback address for the Region. Nothing else may use this name |
| MAIL FROM SPF | TXT | `mail.notify` | Value given by SES |
| DMARC | TXT | `_dmarc` | Exists (checked 2026-12-04): `v=DMARC1; p=none; rua=mailto:dmarc@rihlafragrances.com.au; ruf=mailto:dmarc@rihlafragrances.com.au; sp=none; adkim=r; aspf=r`. It covers `notify` too |

The main domain's own mail records (for the business mailboxes) are separate and must not be changed for this.

## Monitoring (production function)

| Alarm | Metric | Condition |
|---|---|---|
| Function errors | `Errors` | Sum at 1 or more in 5 minutes |
| Visitor-facing failures | `Url5xxCount` | Sum at 1 or more in 5 minutes |
| Spike or abuse | `Invocations` | Sum above the chosen threshold per hour |
| Throttling | `Throttles` | Sum at 1 or more in 5 minutes |

Missing data is treated as "not breaching". Alarms notify the ops SNS topic, which is separate from the enquiry notification topic.

## Promoting a change: staging to production

1. Make and test the change on the `staging` branch preview (test function, dummy Turnstile).
2. If the **Lambda code** changed, paste it into the production function and Deploy. Check `TABLE_KEY` and the other production variables first; they differ from test.
3. If **environment variables** changed, update them on the production function by hand (this file lists them).
4. If **CORS** needs a new origin, add it to the production Function URL.
5. Merge the pull request to `main`. Cloudflare deploys the site.
6. Submit one real enquiry on the live site and check: the item in the production table, the notification email, the confirmation email (with SPF, DKIM and DMARC passing in the headers).
7. Delete the `staging` branch.

Rollback: set `SEND_CONFIRMATION` to `false` to stop customer emails immediately, or revert the merge on `main` to roll the site back.

## Secrets register

| Secret | Where it lives | In the repo? |
|---|---|---|
| Production Turnstile secret | Production Lambda env var, password manager | No |
| AWS root and account credentials | Password manager, hardware key MFA | No |
| Turnstile site key, Function URLs | `config.js`, page source | Yes (public by design) |
| Cloudflare dummy test keys | This file, `config.js` | Yes (public test values) |