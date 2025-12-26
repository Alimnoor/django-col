# Webhook Test

This project now includes a webhook receiver and a simple Go client to test it.

Endpoints (mounted under your Django site):

- `GET /api/v1/payments` - show recent webhook logs (last 10)
- `POST /api/v1/webhook/payment` - receive webhook POSTs

What was added:

- `app.models.WebhookLog` model to store JSON payloads.
- `app.views.webhook_payment` to accept POST requests, save to DB (if migrations applied) and append to `app/logs/webhook_logs.jsonl`.
- `app.urls` and `callback.urls` updated to expose the endpoints under `/api/v1/`.
- `tools/send_webhook.go` - a small Go client to POST the sample payload.

Quick usage

1. Make sure your Django site is reachable (your ngrok URL). If you're using the ngrok URL you mentioned, ensure it's correct (example):

   `https://unludicrous-laciniate-cleora.ngrok-free.dev/api/v1/webhook/payment`

2. (Optional) Apply migrations to enable DB logging:

```bash
python3 manage.py makemigrations
python3 manage.py migrate
```

3. Run the Go client (or use curl). Build/run Go client:

```bash
# from repo root
cd tools
go build -o send_webhook send_webhook.go
# send one request (replace URL if needed)
./send_webhook -url "https://unludicrous-laciniate-cleora.ngrok-free.dev/api/v1/webhook/payment"
# send 10 requests
./send_webhook -url "https://unludicrous-laciniate-cleora.ngrok-free.dev/api/v1/webhook/payment" -n 10
```

Or with curl:

```bash
curl -v -X POST -H "Content-Type: application/json" \
  -d '{"amount":2,"status":"completed","gateway":"mpesa"}' \
  "https://unludicrous-laciniate-cleora.ngrok-free.dev/api/v1/webhook/payment"
```

4. Inspect logs:

- File: `app/logs/webhook_logs.jsonl` (newline-delimited JSON)
- DB: `WebhookLog` table (if migrations applied)
- Quick HTTP: `GET /api/v1/payments` will return recent entries

Notes

- If your ngrok URL starts with `http:///` in your message, remove the extra slashes and use `https://...` or `http://...` as appropriate.
- The view is CSRF-exempt to allow POSTs from external services.
- If you want the Go client to pick up the URL from environment:

```bash
export WEBHOOK_URL="https://unludicrous-laciniate-cleora.ngrok-free.dev/api/v1/webhook/payment"
./send_webhook -n 5
```
