import json
import os
import re
import time
import urllib.parse
import urllib.request
import uuid

import boto3
from botocore.config import Config

# --- Environment variables -------------------------------------------------
# Required:   TABLE_NAME, TOPIC_ARN, TURNSTILE_SECRET
# TABLE_KEY          partition key attribute name of THIS table (default "id")
# SES_SENDER         e.g. Rihla Fragrances <enquiries@notify.rihlafragrances.com.au>
# REPLY_TO           e.g. hello@rihlafragrances.com.au (a mailbox you actually read)
# SEND_CONFIRMATION  "true" to validate the address and send the customer
#                    confirmation (default off; validation costs about 1 cent each)
# NOTIFY_SUBJECT     SNS email subject (default "New Rihla enquiry")
# SES_REGION         defaults to the function's own Region
# Lambda timeout: set to about 15 seconds.

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
TABLE_KEY = os.environ.get("TABLE_KEY", "id")
sns = boto3.client("sns")

# One SESv2 client for both validation and sending. Short timeouts and a single
# attempt, so a slow SES call can never stall saving an enquiry.
sesv2 = boto3.client(
    "sesv2",
    region_name=os.environ.get("SES_REGION", os.environ.get("AWS_REGION", "ap-southeast-2")),
    config=Config(connect_timeout=3, read_timeout=5, retries={"max_attempts": 1, "mode": "standard"}),
)

MAX_BODY = 5000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NAME_RE = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")  # letters in any alphabet
SEND_OK = ("HIGH", "MEDIUM")  # validation verdicts we are willing to email


def resp(status, body):
    # No CORS headers here: the Function URL's CORS settings add them.
    # Adding them in code as well produces duplicates and the browser rejects it.
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def verify_turnstile(token, ip):
    payload = {"secret": os.environ["TURNSTILE_SECRET"], "response": token}
    if ip:
        payload["remoteip"] = ip
    req = urllib.request.Request(
        "https://challenges.cloudflare.com/turnstile/v0/siteverify",
        data=urllib.parse.urlencode(payload).encode(),
    )
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.load(r).get("success", False)


def email_verdict(email):
    """Ask SES Email Validation how deliverable an address looks.
    Returns HIGH, MEDIUM, LOW or UNKNOWN."""
    r = sesv2.get_email_address_insights(EmailAddress=email)
    return (
        r.get("MailboxValidation", {})
        .get("IsValid", {})
        .get("ConfidenceVerdict", "UNKNOWN")
    )

# Change this to a reply time you can actually keep.
REPLY_TIME = "within two business days"

# Skip honorifics so "Mr Smith" becomes "Hi Smith"... or "Hi there" if nothing usable.
TITLES = {"mr", "mrs", "ms", "miss", "mx", "dr", "prof", "sir", "madam"}


def safe_first_name(name):
    # Only echo a plain name back; anything else becomes "there".
    # This stops the form being used to put a stranger's text or links
    # into an email sent from your domain.
    parts = [p.strip(".,") for p in name.split()]
    parts = [p for p in parts if p.lower() not in TITLES]
    first = parts[0] if parts else ""
    if len(first) <= 40 and NAME_RE.fullmatch(first):
        return first
    return "there"


def send_confirmation(name, to_email):
    sesv2.send_email(
        FromEmailAddress=os.environ["SES_SENDER"],
        # enquiries@notify... has no inbox, so replies must go to a real one.
        ReplyToAddresses=[os.environ["REPLY_TO"]],
        Destination={"ToAddresses": [to_email]},
        Content={
            "Simple": {
                "Subject": {"Data": "Your enquiry to Rihla Fragrances", "Charset": "UTF-8"},
                "Body": {
                    "Text": {
                        "Charset": "UTF-8",
                        "Data": (
                            f"Hi {safe_first_name(name)},\n\n"
                            "Thank you for contacting Rihla Fragrances. We've received your "
                            f"enquiry and will reply by email {REPLY_TIME}. "
                            "You can reply to this message if you'd like to add anything.\n\n"
                            "If your question is urgent, message us on WhatsApp: "
                            "https://wa.me/61432925285\n\n"
                            "You're receiving this one-off message because this email address "
                            "was used on the enquiry form at rihlafragrances.com.au. "
                            "If that wasn't you, you can safely ignore it.\n\n"
                            "Rihla Fragrances\n"
                            "Adelaide, South Australia\n"
                            "ABN 51 503 273 644\n"
                        ),
                    }
                },
            }
        },
    )


def log_ses_error(what, e):
    # Log the error type and code only, never the customer's address.
    print(what, type(e).__name__, getattr(e, "response", {}).get("Error", {}).get("Code"))


def lambda_handler(event, context):
    body = event.get("body") or ""
    if len(body.encode("utf-8")) > MAX_BODY:
        return resp(413, {"error": "Request too large"})
    try:
        data = json.loads(body)
    except ValueError:
        return resp(400, {"error": "Invalid JSON"})
    if not isinstance(data, dict):
        return resp(400, {"error": "Invalid payload"})

    if data.get("website"):  # honeypot: bots fill it in
        return resp(200, {"ok": True})  # pretend success

    # Single-line fields: collapse line breaks so they can't fake extra
    # header-style lines (e.g. "From:") in the notification email.
    name = " ".join(str(data.get("name", "")).split())[:100]
    email = str(data.get("email", "")).strip()[:200]
    message = str(data.get("message", "")).strip()[:2000]
    fragrance = " ".join(str(data.get("fragrance", "")).split())[:100]
    if not name or not message or not EMAIL_RE.match(email):
        return resp(400, {"error": "Missing or invalid fields"})

    # Turnstile runs BEFORE anything that costs money (the SES validation call).
    ip = event.get("requestContext", {}).get("http", {}).get("sourceIp")
    try:
        ok = verify_turnstile(str(data.get("turnstileToken", "")), ip)
    except Exception:
        return resp(502, {"error": "Verification unavailable"})
    if not ok:
        return resp(403, {"error": "Verification failed"})

    # Email check: never blocks the enquiry. It only decides whether we auto-reply,
    # and the result is recorded so you can see which addresses looked doubtful.
    confirm = os.environ.get("SEND_CONFIRMATION", "false").lower() == "true"
    verdict = "SKIPPED"
    if confirm:
        try:
            verdict = email_verdict(email)
        except Exception as e:
            verdict = "ERROR"
            log_ses_error("Email validation failed:", e)

    # Save and notify before any customer email, so no enquiry is ever lost.
    item_id = str(uuid.uuid4())
    table.put_item(
        Item={
            TABLE_KEY: item_id,
            "createdAt": int(time.time()),
            "name": name,
            "email": email,
            "message": message,
            "fragrance": fragrance,
            "emailCheck": verdict,
        }
    )
    # The enquiry is already saved, so a failed notification must not show the
    # customer an error (they would resubmit and create a duplicate). Log it as
    # ERROR so a CloudWatch metric filter can alarm on it.
    try:
        sns.publish(
            TopicArn=os.environ["TOPIC_ARN"],
            Subject=os.environ.get("NOTIFY_SUBJECT", "New Rihla enquiry"),
            Message=(
                f"From: {name} <{email}>\n"
                f"Interested in: {fragrance or '-'}\n"
                f"Email check: {verdict}\n\n"
                f"{message}"
            ),
        )
    except Exception as e:
        print("ERROR Notification failed:", type(e).__name__,
              getattr(e, "response", {}).get("Error", {}).get("Code"),
              "enquiry", item_id)

    # Confirmation is best effort: SES sandbox, a bad address or an outage must not
    # turn a saved enquiry into an error page.
    if confirm and verdict in SEND_OK:
        try:
            send_confirmation(name, email)
        except Exception as e:
            log_ses_error("Confirmation email failed:", e)

    return resp(200, {"ok": True})