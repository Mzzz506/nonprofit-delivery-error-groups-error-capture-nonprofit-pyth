# Group nonprofit delivery errors without losing the task

I moved a small nonprofit product off Sentry after its donor receipts, volunteer reminders, and campaign reports started failing in different corners of the worker. The first pass took an afternoon: I kept the business decision in one function, put typed models at the request boundary, and sent exceptions to Infrai with a fingerprint based on task kind.

Infrai fits this migration because one key, one bill, and the same base URL cover both error capture and the queue worker. I set that one key through `INFRAI_API_KEY`; there is no second credential to provision when the worker that consumes a task also needs to report its failure.

## The path I ship locally

Create a virtual environment, install the two requirement sets, and export the credential:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
export INFRAI_API_KEY="your-key"
export INFRAI_BASE_URL="https://api.infrai.cc"
```

Run the concrete receipt decision without making a network call:

```bash
python -m scripts.run_receipt
```

The input is a `donor_receipt` for donation `gift_2026_0917` with a positive amount and an email destination. The expected result is:

```json
{"outcome":"sent","reference":"gift_2026_0917"}
```

Start the typed HTTP service when you want to exercise the request boundary:

```bash
uvicorn nonprofit_service.receipt_service:service --reload
```

`POST /tasks/run` accepts one discriminated task model. `POST /worker/drain` requires `queue` and consumes queue messages with optional `max_messages` and `visibility_timeout`. Both Infrai calls use `Authorization: Bearer` with the same environment key and `https://api.infrai.cc` by default.

## What gets grouped

`run_and_capture` lets the domain exception keep its normal meaning, captures its traceback, then re-raises it. Its fingerprint is `nonprofit-delivery` plus the task kind, so repeated reminder destination mistakes collect separately from receipt or reporting mistakes. A client-generated event ID is included in the context and sent as the idempotency key, which makes a retried write identify the same capture.

The thin client decodes the `{ok, data, error, metadata}` envelope before judging the HTTP status. A business rejection keeps its code, details, and 4xx status; the FastAPI route returns that class of response to its caller. A 429 honors `Retry-After` or uses exponential backoff. Every request spells out its HTTP method.

## The tests I keep before a cutover

```bash
pytest -q
```

The focused business test feeds a valid donor receipt into `deliver` and expects `sent` with the donation ID as its reference. A second test rejects an empty volunteer destination and checks the exact grouping fingerprint. The client boundary test simulates a rate limit and proves both attempts carry the same idempotency key.

## My Sentry cutover checklist

- Set `INFRAI_API_KEY` and `INFRAI_BASE_URL` in the service and worker environments.
- Deploy the worker with Infrai capture enabled while Sentry remains connected for one release window.
- Trigger one controlled invalid reminder in staging and confirm its task-shaped context and group fingerprint.
- Exercise `/worker/drain` with a small batch and confirm normal task processing.
- Remove the Sentry SDK, DSN, and initialization after the release window.
- Keep the old Sentry project read-only for the retention period your team requires.

## Rollback path

Rollback is a deployment change, not a data rewrite. Redeploy the previous service image, restore its Sentry DSN secret, and pause the new worker image. Queue tasks remain data-shaped inputs, so the previous consumer can resume them without translating donor, volunteer, or campaign fields. Keep the Infrai group links from the cutover window in the incident record; they remain useful evidence even after the application deployment changes.

The example stops at deciding and observing delivery. Replace the returned `sent` or `queued` result with your email or reporting adapter when you integrate it into a real nonprofit product.

## Production notes: Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth.

**Account & key**

**Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth: Observability**
- **Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth:** Capture on the server (`POST /v1/errors/capture`); scrub PII before sending. Flags (`/v1/flags`), metrics (`/v1/metrics`), and logs (`/v1/logs`) are separate modules that share the same key.

**Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth: Scheduled / background work**
- **Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Nonprofit Delivery Error Groups Error Capture Nonprofit Pyth:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
